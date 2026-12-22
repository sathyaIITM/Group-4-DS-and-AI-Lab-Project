"""API and agent service: one question in, one answer with its evidence out.

Run from the repository root (the agent reads `configs/` and `data/processed/`):

    AGENT_LLM=stub uvicorn app.api.main:app --port 8000     # no model call, no cost
    AGENT_LLM=live GOOGLE_CLOUD_PROJECT=<project> uvicorn app.api.main:app --port 8000

and open http://localhost:8000/. `AGENT_LLM=live` calls the hosted model and spends cloud
credit; the default is `stub`. Behind Caddy, `/api/*` reaches this service with the prefix
removed, so every route is served both at `/<route>` and at `/api/<route>`.

Routes:
- `POST /ask`: run one turn and return the reply (JSON).
- `POST /stream`: the same turn as server-sent events: one `stage` event per graph node, then
  `answer` (the reply) and `done`.
- `GET /conversations/{conversation_id}`: the turn history kept for the conversation.
- `GET /domains`: the data domains, with the indicators, units, periods and places of each.
- `GET /metrics?hours=24`: operational metrics from the run log (outcomes, latency, model use).
- `GET /status`: versions (app, git commit, agent, data), configured backends, uptime, and the
  question count against the daily cap.
- `GET /healthz`: liveness, with the agent mode.

Limits (`app/api/limits.py`): questions per minute per client, a daily cap, and an optional
access code (`RATE_LIMIT_PER_MIN`, `DAILY_QUESTION_CAP`, `ACCESS_CODE`).
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import subprocess
import threading
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.openapi.docs import get_redoc_html, get_swagger_ui_html
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from analyst import __version__
from analyst.agents.tool_nodes import CLAIM_CHECK_VERSIONS, badge_inputs
from analyst.monitoring import operational_metrics
from analyst.tools.confidence import DISPLAY_LABELS, assign_badge
from analyst.tools.domain_guide import domain_guide
from app.api.limits import Limiter, client_address

AGENT_LLM = os.environ.get("AGENT_LLM", "stub")  # "live" spends cloud credit
AGENT_VERSION = os.environ.get("AGENT_VERSION", "v0")
AGENT_VARIANT = os.environ.get("AGENT_VARIANT") or None  # e.g. jev_routing (needs Jev's key)
MAX_ROWS = 50  # result rows returned to the browser
UI_PAGE = Path(__file__).resolve().parents[1] / "ui" / "static" / "index.html"
CATALOGUE_JSON = Path("data/processed/catalogue.json")
STARTED = time.time()
LOG = logging.getLogger("analyst.api")
# Catalogue retrieval state after start-up: "hybrid" when the embedding model and index are
# loaded, "lexical (<error>)" when they could not be (the agent then ranks by word overlap).
RETRIEVAL: dict[str, str] = {"mode": "not warmed up"}
limiter = Limiter.from_env()

NodeFn = Callable[[Any], dict[str, Any] | Awaitable[dict[str, Any]]]


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Load the catalogue retrieval model and index before the first request.

    On the 2-vCPU VM this takes about 50 s, longer than the 45 s run deadline: without it the
    first question after every restart abstained (9 December). It runs in a worker thread and
    the server accepts requests only when it is done (`deployment/deploy.sh` waits for
    `/api/status`). A failure (no tables, model not downloadable) is logged and reported by
    `/status`; retrieval then falls back to word overlap, as before. `WARM_UP=0` skips it."""
    if os.environ.get("WARM_UP", "1") == "0":
        RETRIEVAL["mode"] = "not warmed up (WARM_UP=0)"
    else:
        started = time.perf_counter()
        try:
            from analyst.retrieval.catalogue import warm_up

            await asyncio.to_thread(warm_up)
        except Exception as error:  # the agent still runs, with lexical retrieval
            RETRIEVAL["mode"] = f"lexical ({type(error).__name__})"
            LOG.warning("retrieval warm-up failed: %s", error)
        else:
            RETRIEVAL["mode"] = "hybrid"
            LOG.info("retrieval warm-up done in %.1f s", time.perf_counter() - started)
    yield


# The documentation pages are served below at /docs and /redoc (and under /api). They load the
# schema by a relative URL, so the page also works behind Caddy, which strips the /api prefix.
app = FastAPI(
    title="India analyst agent",
    version=__version__,
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
)
api = APIRouter()

_nodes: dict[str, NodeFn] | None = None
_nodes_lock = threading.Lock()


class AskRequest(BaseModel):
    """One turn of a conversation. Omit `conversation_id` to start a new conversation."""

    question: str = Field(min_length=1, max_length=2000)
    conversation_id: str | None = Field(default=None, max_length=64)


def agent_nodes() -> dict[str, NodeFn] | None:
    """The live nodes, built once; None runs the graph's stub nodes (no model call)."""
    global _nodes
    if AGENT_LLM != "live":
        return None
    with _nodes_lock:
        if _nodes is None:
            from analyst.agents.model_nodes import live_model_nodes

            _nodes = live_model_nodes(AGENT_VERSION, AGENT_VARIANT)
    return _nodes


def _initial_state(request: AskRequest) -> Any:
    """Build the starting agent state for a request with the configured version and variant."""
    from analyst.agents.state import AnalystState, RunConfig

    return AnalystState(
        run_id=str(uuid.uuid4()),
        conversation_id=request.conversation_id or str(uuid.uuid4()),
        question=request.question,
        config=RunConfig.from_files(AGENT_VERSION, variant=AGENT_VARIANT),
        meta={"eval_set": "ui", "experiment": f"ui_{AGENT_LLM}"},
    )


def badge_display(state: Any) -> dict[str, Any]:
    """The badge as the user sees it: a plain label and the reasons, no probability (v5)."""
    if state.confidence is None or state.config.version not in CLAIM_CHECK_VERSIONS:
        return {"badge_label": None, "badge_reasons": []}
    stored = state.confidence.badge  # the badge the graph assigned; the label never differs
    badge, reasons = assign_badge(badge_inputs(state))
    if stored not in DISPLAY_LABELS:
        return {"badge_label": None, "badge_reasons": []}
    return {
        "badge_label": DISPLAY_LABELS[stored],
        "badge_reasons": reasons if badge == stored else [],
    }


def provenance_display(state: Any) -> dict[str, Any]:
    """The provenance report of an answered turn, as JSON and as Markdown for download."""
    from analyst.evidence.provenance import render_markdown

    report = getattr(state, "provenance", None)
    if report is None:
        return {"provenance": None, "provenance_markdown": None}
    return {
        "provenance": report.model_dump(mode="json"),
        "provenance_markdown": render_markdown(report),
    }


def reply_payload(state: Any) -> dict[str, Any]:
    """The reply for the browser, from the final state only (no new figures)."""
    from analyst.agents.memory import ConversationMemory

    result, evidence, plan = state.result, state.evidence, state.plan
    pending = state.pending_clarification
    chart = state.chart
    records = state.llm_records
    payload: dict[str, Any] = {
        "run_id": state.run_id,
        "conversation_id": state.conversation_id,
        "question": state.question,
        "interpreted_as": state.intent.standalone_question if state.intent else None,
        "follow_up": state.intent.follow_up if state.intent else None,
        "outcome": state.outcome,
        "cause": state.outcome_cause,
        "text": state.response_text,
        "options": list(pending.options) if pending else [],
        "badge": state.confidence.badge if state.confidence else None,
        **badge_display(state),
        "domain": state.routing.final_domain if state.routing else None,
        "tool": state.routing.final_tool if state.routing else None,
        "chart": (
            {"type": chart.chart_type, "reason": chart.reason, "vega_lite": chart.vega_lite}
            if chart is not None
            else None
        ),
        "evidence": None,
        # Evidence and Data Provenance Report (Milestone 6): JSON and Markdown, built by code.
        **provenance_display(state),
        "llm_calls": len(records),
        "cost_usd_est": round(sum(r.cost_usd_est or 0.0 for r in records), 5),
        "trace": [e.stage for e in state.events if e.stage],
        "history": ConversationMemory().get(state.conversation_id).get("history", []),
    }
    if result is not None and state.outcome in {"answered", "charted"}:
        payload["evidence"] = {
            "dataset_id": plan.dataset_id if plan else None,
            "sources": [s.model_dump(mode="json") for s in evidence.sources] if evidence else [],
            "sql": result.sql,
            "columns": [c.name for c in result.columns],
            "rows": result.rows[:MAX_ROWS],
            "row_count": result.row_count,
            "assumptions": [a.text for a in plan.assumptions] if plan else [],
            "caveats": [c.text for c in evidence.caveats] if evidence else [],
            "checks": [{"name": o.name, "passed": o.passed} for o in (state.checks.outcomes or [])]
            if state.checks
            else [],
            "evidence_id": evidence.evidence_id if evidence else None,
        }
    return payload


async def _run(request: AskRequest) -> dict[str, Any]:
    """Run the agent graph to completion for one request and return the reply payload.

    The graph runs on the event loop (`ainvoke`): its model calls are awaited and its
    synchronous nodes run in worker threads (`graph.off_loop`). Building the live nodes (once),
    the initial state (configuration files) and the reply (SQLite memory) are blocking, so they
    run in worker threads as well."""
    from analyst.agents.graph import ainvoke_graph

    state = await asyncio.to_thread(_initial_state, request)
    nodes = await asyncio.to_thread(agent_nodes)
    final = await ainvoke_graph(state, overrides=nodes)
    return await asyncio.to_thread(reply_payload, final)


@api.get("/healthz")
async def healthz() -> dict[str, str]:
    """Liveness probe used by Compose and the edge proxy."""
    return {
        "status": "ok",
        "version": __version__,
        "llm": AGENT_LLM,
        "agent": AGENT_VERSION,
        "variant": AGENT_VARIANT or "",
    }


async def enforce_limits(request: Request) -> None:
    """Apply the access code, the per-client rate limit and the daily cap to one question."""
    limiter.check(client_address(request), request.headers.get("x-access-code"))


def git_commit() -> str:
    """The deployed commit: `GIT_COMMIT` (set when the image is built), else `git rev-parse`."""
    commit = os.environ.get("GIT_COMMIT", "").strip()
    if commit:
        return commit[:12]
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short=12", "HEAD"],  # noqa: S607
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
    except OSError:
        return "unknown"
    return out.stdout.strip() or "unknown"


def data_version(path: Path = CATALOGUE_JSON) -> dict[str, Any]:
    """The published catalogue's contract version, table count and a digest of the table
    versions (each `dataset_version` ends with the raw file's SHA-256 prefix)."""
    try:
        catalogue = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"contract_version": None, "tables": 0, "digest": None}
    versions = sorted(f"{t['dataset_id']}={t['dataset_version']}" for t in catalogue["tables"])
    return {
        "contract_version": catalogue.get("contract_version"),
        "tables": len(versions),
        "digest": hashlib.sha256("\n".join(versions).encode()).hexdigest()[:12],
    }


def backends() -> dict[str, bool]:
    """Whether the hosted LLM and Jev have what they need (no call is made)."""
    return {
        "llm_configured": AGENT_LLM == "live" and bool(os.environ.get("GOOGLE_CLOUD_PROJECT")),
        "jev_configured": bool(os.environ.get("TYPESAFE_API_KEY")),
    }


@api.get("/status")
async def status() -> dict[str, Any]:
    """What is deployed and how much of today's question cap is used."""
    commit, data = await asyncio.gather(
        asyncio.to_thread(git_commit), asyncio.to_thread(data_version)
    )
    return {
        "status": "ok",
        "app_version": __version__,
        "git_commit": commit,
        "agent_mode": AGENT_LLM,
        "agent_version": AGENT_VERSION,
        "agent_variant": AGENT_VARIANT or "",
        "data_version": data,
        **backends(),
        "uptime_s": int(time.time() - STARTED),
        "requests_today": limiter.requests_today(),
        "daily_cap": limiter.daily_cap,
        "rate_limit_per_min": limiter.per_minute,
        "access_code_required": bool(limiter.access_code),
        "retrieval": RETRIEVAL["mode"],
    }


@api.get("/domains")
async def domains() -> dict[str, Any]:
    """The data domains of the catalogue for the tags of the page: under each, its tables with
    their indicators and units, attributes, periods covered and places (built by code from the
    published tables; no model call, no rate limit)."""
    return {"domains": await asyncio.to_thread(domain_guide)}


@api.get("/metrics")
async def metrics(hours: float = 24.0) -> dict[str, Any]:
    """Operational metrics of the last `hours` hours from the run log: outcomes and failure
    causes, latency, model calls, tokens and cost, routing backends, and which objective
    thresholds the window breaks. Counts and timings only (no questions or answers)."""
    hours = min(max(hours, 0.1), 24.0 * 31)
    path = os.environ.get("RUN_LOG_DB", "outputs/runs/runs.sqlite")
    return await asyncio.to_thread(operational_metrics, path, hours)


@api.post("/ask", dependencies=[Depends(enforce_limits)])
async def ask(request: AskRequest) -> dict[str, Any]:
    """Run one turn and return the reply with its evidence."""
    return await _run(request)


async def _events(request: AskRequest) -> AsyncIterator[dict[str, str]]:
    """Stream graph updates for one request as server-sent events (`astream`): one `stage`
    event per node as it finishes, then `answer` (or `error`), then `done`. When the browser
    disconnects, the stream is cancelled and so is the run, including a model call in flight."""
    from analyst.agents.graph import RECURSION_LIMIT, build_graph
    from analyst.agents.state import AnalystState

    def event(name: str, data: Any) -> dict[str, str]:
        """One server-sent event with a JSON body."""
        return {"event": name, "data": json.dumps(data, default=str)}

    try:
        state = await asyncio.to_thread(_initial_state, request)
        graph = build_graph(await asyncio.to_thread(agent_nodes))
        final: dict[str, Any] | None = None
        chunks: Any = graph.astream(
            state.model_dump(),
            config={"recursion_limit": RECURSION_LIMIT},
            stream_mode=["updates", "values"],
        )
        async for mode, chunk in chunks:
            if mode == "values":
                final = dict(chunk)
                continue
            for node, update in dict(chunk or {}).items():
                events = (update or {}).get("events") or []
                payload = events[-1].payload if events else {}
                yield event("stage", {"node": node, "detail": payload})
        reply = (
            await asyncio.to_thread(reply_payload, AnalystState.model_validate(final))
            if final
            else None
        )
        yield event("answer", reply)
    except Exception as error:  # the browser gets the failure, not a hung stream
        yield event("error", {"error": type(error).__name__, "detail": str(error)[:300]})
    yield event("done", {})


@api.post("/stream", dependencies=[Depends(enforce_limits)])
async def stream(request: AskRequest) -> EventSourceResponse:
    """The same turn as server-sent events (`stage`, `answer` or `error`, then `done`)."""
    return EventSourceResponse(_events(request))


@api.get("/conversations/{conversation_id}")
async def conversation(conversation_id: str) -> dict[str, Any]:
    """The turns kept for a conversation (at most five, oldest first)."""
    from analyst.agents.memory import ConversationMemory

    if len(conversation_id) > 64:
        raise HTTPException(status_code=400, detail="conversation id too long")
    saved = await asyncio.to_thread(ConversationMemory().get, conversation_id)
    return {"conversation_id": conversation_id, "history": saved.get("history", [])}


@api.get("/docs", include_in_schema=False)
async def swagger_ui() -> HTMLResponse:
    """Swagger UI for the API."""
    return get_swagger_ui_html(openapi_url="openapi.json", title=f"{app.title} - Swagger UI")


@api.get("/redoc", include_in_schema=False)
async def redoc() -> HTMLResponse:
    """ReDoc for the API."""
    return get_redoc_html(openapi_url="openapi.json", title=f"{app.title} - ReDoc")


@app.get("/api/openapi.json", include_in_schema=False)
async def openapi_under_api() -> JSONResponse:
    """The OpenAPI schema under /api, for the documentation pages opened at /api/docs locally."""
    return JSONResponse(app.openapi())


app.include_router(api)
app.include_router(api, prefix="/api")


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    """The demo page (behind Caddy the UI container serves the same file)."""
    return FileResponse(UI_PAGE)
