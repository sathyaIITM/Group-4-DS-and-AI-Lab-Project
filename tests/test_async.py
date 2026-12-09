"""The asynchronous agent: model calls are awaited, synchronous nodes leave the event loop, and the
synchronous entry points run the same code."""

from __future__ import annotations

import asyncio
import inspect
import threading
import time
from typing import Any

import httpx
import pytest

from analyst.agents.graph import NODE_NAMES, build_graph, off_loop
from analyst.agents.state import AnalystState
from analyst.inference import llm
from analyst.inference.llm import (
    ChatRequest,
    LlmError,
    RateLimitedError,
    TransientError,
    async_http_transport,
)
from analyst.utils.aio import resolve, run_sync

REPLY = {
    "model": "google/gemini-test",
    "choices": [{"message": {"content": '{"a": 1}'}, "finish_reason": "stop"}],
    "usage": {"prompt_tokens": 7, "completion_tokens": 3},
}


def _patch_async_client(monkeypatch: pytest.MonkeyPatch, handler: Any) -> list[float | None]:
    """Route httpx.AsyncClient through a mock transport; return the timeouts it was built with."""
    real = httpx.AsyncClient
    timeouts: list[float | None] = []

    def build(*args: Any, **kwargs: Any) -> httpx.AsyncClient:
        timeouts.append(kwargs.get("timeout"))
        return real(*args, transport=httpx.MockTransport(handler), **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", build)
    return timeouts


def _request() -> ChatRequest:
    return ChatRequest(system="s", user="u", model="google/gemini-test", temperature=0.0)


def test_every_graph_node_is_a_coroutine() -> None:
    graph = build_graph()
    for name in NODE_NAMES:
        runnable = graph.builder.nodes[name].runnable
        assert getattr(runnable, "afunc", None) is not None, name


def test_a_synchronous_node_runs_off_the_event_loop() -> None:
    seen: list[str] = []

    def node(state: AnalystState) -> dict[str, Any]:
        seen.append(threading.current_thread().name)
        return {}

    wrapped = off_loop(node)
    assert inspect.iscoroutinefunction(wrapped)

    async def main() -> str:
        await wrapped(AnalystState(question="q"))
        return threading.current_thread().name

    loop_thread = asyncio.run(main())
    assert seen and seen[0] != loop_thread

    async def already(state: AnalystState) -> dict[str, Any]:
        return {}

    assert off_loop(already) is already


def test_the_async_transport_matches_the_sync_one(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.headers["Authorization"])
        if len(calls) == 1:
            return httpx.Response(401)  # an expired token: refreshed and retried once
        return httpx.Response(200, json=REPLY)

    tokens = iter(["old", "new"])
    cleared: list[bool] = []
    monkeypatch.setattr(llm, "clear_token", lambda: cleared.append(True))
    timeouts = _patch_async_client(monkeypatch, handler)
    send = async_http_transport("https://example.test/v1", lambda: next(tokens), timeout_s=20.0)
    reply = asyncio.run(send(_request()))
    assert reply.content == '{"a": 1}' and reply.tokens_in == 7 and reply.tokens_out == 3
    assert calls == ["Bearer old", "Bearer new"] and cleared == [True]
    assert timeouts == [20.0]  # the per-request timeout from configs/model.yaml


@pytest.mark.parametrize(
    ("status", "error"),
    [(429, RateLimitedError), (503, TransientError), (400, LlmError)],
)
def test_the_async_transport_classifies_errors_as_before(
    monkeypatch: pytest.MonkeyPatch, status: int, error: type[Exception]
) -> None:
    _patch_async_client(monkeypatch, lambda request: httpx.Response(status, text="no"))
    send = async_http_transport("https://example.test/v1", lambda: "t")
    with pytest.raises(error):
        asyncio.run(send(_request()))


def test_a_network_failure_is_transient(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    _patch_async_client(monkeypatch, handler)
    send = async_http_transport("https://example.test/v1", lambda: "t")
    with pytest.raises(TransientError):
        asyncio.run(send(_request()))


def test_the_decision_client_has_an_async_form(monkeypatch: pytest.MonkeyPatch) -> None:
    from analyst.decisions.system_one import SystemOneClient

    body = {
        "answers": {
            "domain": {
                "choice": "labour",
                "confidence": 0.9,
                "probabilities": {"labour": 0.9, "rainfall": 0.1},
            }
        },
        "usage": {"input_tokens": 12},
    }
    _patch_async_client(monkeypatch, lambda request: httpx.Response(200, json=body))
    client = SystemOneClient("https://example.test", "jev", timeout_s=10.0)
    from analyst.decisions.router import _question

    answer = asyncio.run(client.aask_choice({"state": "s"}, {"domain": _question("domain")}))
    assert answer.answers["domain"].probabilities["labour"] == 0.9
    assert answer.input_tokens == 12


def test_run_sync_runs_a_coroutine_and_refuses_inside_a_loop() -> None:
    async def value() -> int:
        return 3

    assert run_sync(value()) == 3
    assert asyncio.run(resolve(4)) == 4

    async def nested() -> None:
        run_sync(value())

    with pytest.raises(RuntimeError, match="running event loop"):
        asyncio.run(nested())


@pytest.mark.usefixtures("agent_cwd")
def test_concurrent_questions_overlap_on_the_api(monkeypatch: pytest.MonkeyPatch) -> None:
    """Two questions whose model call waits 0.5 s finish in about 0.5 s together, not 1 s: the
    server does not serialise them (measured after one warm-up question)."""
    import app.api.main as api
    from app.api.limits import Limiter
    from fastapi.testclient import TestClient

    async def slow_route(state: AnalystState) -> dict[str, Any]:
        await asyncio.sleep(0.5)  # a model call in flight
        from analyst.agents.stubs import make_stub

        result: dict[str, Any] = await resolve(make_stub("route_tool_and_domain")(state))
        return result

    monkeypatch.setattr(api, "AGENT_LLM", "stub")
    monkeypatch.setattr(api, "limiter", Limiter(per_minute=0, daily_cap=0))
    monkeypatch.setattr(api, "agent_nodes", lambda: {"route_tool_and_domain": slow_route})

    async def both() -> float:
        transport = httpx.ASGITransport(app=api.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
            warm = await client.post("/api/ask", json={"question": "Rainfall in Kerala"})
            assert warm.status_code == 200  # first question loads the embedding model
            started = time.perf_counter()
            replies = await asyncio.gather(
                *(
                    client.post("/api/ask", json={"question": f"Rainfall in Kerala {i}"})
                    for i in range(2)
                )
            )
            assert all(r.status_code == 200 for r in replies)
            return time.perf_counter() - started

    TestClient(api.app)  # start-up checks
    elapsed = asyncio.run(both())
    assert elapsed < 0.95, elapsed
