"""Final review (15 Dec 2026): five-turn conversations and the domain tags of the page."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from analyst.agents.memory import ConversationMemory
from analyst.agents.state import Limits
from analyst.tools.domain_guide import domain_guide, ungrouped

DATA = Path(__file__).resolve().parents[1] / "data" / "processed" / "catalogue.json"
needs_data = pytest.mark.skipif(not DATA.exists(), reason="data/processed/ is empty")


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    import app.api.main as api
    from app.api.limits import Limiter

    monkeypatch.setattr(api, "AGENT_LLM", "stub")
    monkeypatch.setattr(api, "limiter", Limiter(per_minute=0, daily_cap=0))
    return TestClient(api.app)


def test_five_turns_are_the_configured_window() -> None:
    assert Limits().history_turns == 5
    import yaml

    agent = yaml.safe_load(Path("configs/agent.yaml").read_text(encoding="utf-8"))
    assert agent["limits"]["history_turns"] == 5


def test_memory_keeps_the_configured_number_of_turns(tmp_path: Path) -> None:
    memory = ConversationMemory(tmp_path / "m.sqlite")
    for k in range(1, 8):
        memory.save("c1", turn={"question": f"q{k}"}, keep=5)
    assert [t["question"] for t in memory.get("c1")["history"]] == ["q3", "q4", "q5", "q6", "q7"]


@pytest.mark.usefixtures("agent_cwd")
def test_a_sixth_turn_still_sees_the_five_before_it(client: TestClient) -> None:
    questions = [
        "Show monthly rainfall in Kerala",
        "And Odisha?",
        "What about 2015?",
        "Compare the two",
        "Now Bihar",
        "Go back to Kerala",
    ]
    conversation = None
    for question in questions:
        body = client.post(
            "/api/ask", json={"question": question, "conversation_id": conversation}
        ).json()
        conversation = body["conversation_id"]
    assert [t["question"] for t in body["history"]] == questions[1:]


@needs_data
def test_every_catalogue_table_is_under_a_domain_tag() -> None:
    assert ungrouped() == []
    guide = domain_guide()
    labels = [d["label"] for d in guide]
    assert labels == ["Labour", "Agriculture", "Rainfall", "Prices and Economy", "Health", "Crime"]
    assert sum(len(d["tables"]) for d in guide) == 14


@needs_data
def test_a_domain_shows_measures_units_periods_and_places() -> None:
    labour = next(d for d in domain_guide() if d["key"] == "labour")
    plfs = next(t for t in labour["tables"] if t["dataset_id"] == "plfs_state_ur_usual_status")
    assert plfs["indicators"][0]["unit"] == "per cent"
    assert (plfs["periods"]["first"], plfs["periods"]["last"]) == ("2017-18", "2021-22")
    levels = {g["level"]: g["places"] for g in plfs["geography"]}
    assert levels["national"] == 1 and levels["state"] >= 36
    crops = next(
        t
        for d in domain_guide()
        for t in d["tables"]
        if t["dataset_id"] == "crop_production_district"
    )
    assert {a["name"] for a in crops["attributes"]} == {"crop", "season"}
    assert "tonnes" in {i["unit"] for i in crops["indicators"]}


@needs_data
@pytest.mark.usefixtures("agent_cwd")
def test_the_api_lists_the_domains_without_a_model_call(client: TestClient) -> None:
    body = client.get("/api/domains").json()
    assert next(d["key"] for d in body["domains"]) == "labour"
    assert all(d["examples"] for d in body["domains"])


def test_rate_limits_are_shared_by_workers_and_kept_across_restarts(tmp_path: Path) -> None:
    from app.api.limits import Limiter
    from fastapi import HTTPException

    store = tmp_path / "limits.sqlite"
    worker_a = Limiter(per_minute=2, daily_cap=3, store=store)
    worker_b = Limiter(per_minute=2, daily_cap=3, store=store)
    worker_a.check("1.2.3.4", None)
    worker_b.check("1.2.3.4", None)
    with pytest.raises(HTTPException) as rate:
        worker_a.check("1.2.3.4", None)  # the third in a minute, counted across both workers
    assert rate.value.status_code == 429 and "a minute" in rate.value.detail
    restarted = Limiter(per_minute=2, daily_cap=3, store=store)
    assert restarted.requests_today() == 2
    restarted.check("5.6.7.8", None)
    with pytest.raises(HTTPException) as cap:
        restarted.check("9.9.9.9", None)
    assert "daily limit" in cap.value.detail


def test_the_store_can_be_switched_off(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.limits import Limiter

    monkeypatch.setenv("LIMITS_STORE", "memory")
    assert Limiter.from_env().store is None


def _log_turn(db_path: Path, k: int, outcome: str, ms: int, eval_set: str = "ui") -> None:
    import sqlite3
    from datetime import UTC, datetime

    with sqlite3.connect(db_path) as db:
        db.execute(
            "INSERT INTO runs (run_id, conversation_id, turn, question, eval_set, started_at, "
            "ended_at, duration_ms, first_event_ms, version, outcome, cause, llm_calls, tokens_in, "
            "tokens_out, cost_usd_est, deadline_hit, schema_version) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1)",
            (
                f"r{k}",
                "c",
                1,
                "secret question",
                eval_set,
                datetime.now(UTC).isoformat(),
                datetime.now(UTC).isoformat(),
                ms,
                300,
                "v5",
                outcome,
                "backend_error" if outcome == "failed" else None,
                4,
                1000,
                100,
                0.01,
                0,
            ),
        )
        db.execute(
            "INSERT INTO decisions (run_id, seq, decision, backend, escalated, fallback) "
            "VALUES (?, 1, 'domain', 'jev', 0, 0)",
            (f"r{k}",),
        )


def test_metrics_summarise_served_turns_without_their_text(tmp_path: Path) -> None:
    from analyst.agents.runlog import RunLogger
    from analyst.monitoring import operational_metrics

    path = tmp_path / "runs.sqlite"
    RunLogger(path)
    for k in range(9):
        _log_turn(path, k, "answered", 6000)
    _log_turn(path, 9, "failed", 30000)
    _log_turn(path, 10, "answered", 1000, eval_set="e2e_test")  # an evaluation run: left out
    report = operational_metrics(path, hours=1)
    assert report["turns"] == 10 and report["outcomes"] == {"answered": 9, "failed": 1}
    assert report["causes"] == {"backend_error": 1}
    assert report["turn_latency_s"]["p95"] == 30.0
    assert report["model_usage"]["cost_per_answer_usd_est"] == round(0.10 / 9, 5)
    assert report["routing"]["backends"] == {"domain:jev": 10}
    assert any("failure rate" in a for a in report["attention"])
    assert "secret question" not in str(report)
    assert operational_metrics(path, hours=1, include_evaluation=True)["turns"] == 11


@pytest.mark.usefixtures("agent_cwd")
def test_the_api_reports_metrics(client: TestClient) -> None:
    client.post("/api/ask", json={"question": "Show monthly rainfall in Kerala"})
    body = client.get("/api/metrics?hours=1").json()
    assert body["turns"] == 1 and body["window_hours"] == 1.0
