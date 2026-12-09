"""The API on the stub agent (no model call): ask, stream, and the history across turns."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.usefixtures("agent_cwd")


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    import app.api.main as api
    from app.api.limits import Limiter

    monkeypatch.setattr(api, "AGENT_LLM", "stub")
    monkeypatch.setattr(api, "limiter", Limiter(per_minute=0, daily_cap=0))  # 0 = no limit
    return TestClient(api.app)


def test_health_reports_the_agent_mode(client: TestClient) -> None:
    for path in ("/healthz", "/api/healthz"):
        body = client.get(path).json()
        assert body["status"] == "ok" and body["llm"] == "stub"


def test_ask_returns_a_reply_and_starts_a_conversation(client: TestClient) -> None:
    body = client.post("/api/ask", json={"question": "Show monthly rainfall in Kerala"}).json()
    assert body["conversation_id"] and body["run_id"]
    assert body["outcome"] is not None
    assert body["trace"][0] == "receive_request"
    assert [t["question"] for t in body["history"]] == ["Show monthly rainfall in Kerala"]


def test_a_second_turn_sees_the_first_in_its_history(client: TestClient) -> None:
    first = client.post("/ask", json={"question": "Show monthly rainfall in Kerala"}).json()
    second = client.post(
        "/ask", json={"question": "And Odisha?", "conversation_id": first["conversation_id"]}
    ).json()
    assert second["conversation_id"] == first["conversation_id"]
    assert [t["question"] for t in second["history"]] == [
        "Show monthly rainfall in Kerala",
        "And Odisha?",
    ]
    history = client.get(f"/api/conversations/{first['conversation_id']}").json()["history"]
    assert len(history) == 2


def test_stream_sends_stages_then_the_answer(client: TestClient) -> None:
    with client.stream("POST", "/api/stream", json={"question": "Show rainfall in Kerala"}) as r:
        text = "".join(r.iter_text())
    names = [
        line.split(":", 1)[1].strip() for line in text.splitlines() if line.startswith("event:")
    ]
    assert names[0] == "stage" and names[-2:] == ["answer", "done"]
    answer = next(
        json.loads(block.split("data:", 1)[1])
        for block in text.split("\r\n\r\n")
        if block.startswith("event: answer")
    )
    assert answer["run_id"] and answer["outcome"] is not None


def test_the_page_is_served(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200 and "India Data Analyst" in response.text


def test_an_empty_question_is_rejected(client: TestClient) -> None:
    assert client.post("/ask", json={"question": ""}).status_code == 422


def test_status_reports_versions_backends_and_the_cap(client: TestClient) -> None:
    for path in ("/status", "/api/status"):
        body = client.get(path).json()
        assert body["status"] == "ok" and body["agent_mode"] == "stub"
        assert body["git_commit"] and body["app_version"]
        assert {"llm_configured", "jev_configured", "uptime_s", "requests_today"} <= set(body)
        data = body["data_version"]
        if Path("data/processed/catalogue.json").exists():
            assert data["tables"] >= 1 and len(data["digest"]) == 12
        else:  # a fresh checkout (CI): the tables are git-ignored
            assert data == {"contract_version": None, "tables": 0, "digest": None}


def test_the_rate_limit_answers_429_with_a_plain_message(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    import app.api.main as api
    from app.api.limits import Limiter

    monkeypatch.setattr(api, "limiter", Limiter(per_minute=2, daily_cap=0))
    question = {"question": "Show monthly rainfall in Kerala"}
    assert client.post("/api/ask", json=question).status_code == 200
    assert client.post("/api/ask", json=question).status_code == 200
    blocked = client.post("/api/ask", json=question)
    assert blocked.status_code == 429 and "a minute" in blocked.json()["detail"]
    assert blocked.headers["retry-after"]
    other = client.post("/api/ask", json=question, headers={"X-Forwarded-For": "10.0.0.9"})
    assert other.status_code == 200  # the limit is per client address


def test_the_daily_cap_stops_every_client_and_shows_in_status(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    import app.api.main as api
    from app.api.limits import Limiter

    monkeypatch.setattr(api, "limiter", Limiter(per_minute=0, daily_cap=1))
    question = {"question": "Show monthly rainfall in Kerala"}
    assert client.post("/api/ask", json=question).status_code == 200
    blocked = client.post("/api/stream", json=question, headers={"X-Forwarded-For": "10.0.0.8"})
    assert blocked.status_code == 429 and "daily limit" in blocked.json()["detail"]
    status = client.get("/api/status").json()
    assert status["requests_today"] == 1 and status["daily_cap"] == 1


def test_an_access_code_is_required_when_set(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    import app.api.main as api
    from app.api.limits import Limiter

    monkeypatch.setattr(api, "limiter", Limiter(per_minute=0, daily_cap=0, access_code="s3cret"))
    question = {"question": "Show monthly rainfall in Kerala"}
    assert client.post("/api/ask", json=question).status_code == 401
    ok = client.post("/api/ask", json=question, headers={"X-Access-Code": "s3cret"})
    assert ok.status_code == 200
    assert client.get("/api/status").json()["access_code_required"] is True


def test_a_question_over_2000_characters_is_rejected(client: TestClient) -> None:
    assert client.post("/api/ask", json={"question": "x" * 2001}).status_code == 422


def test_start_up_warms_retrieval_and_reports_it(monkeypatch: pytest.MonkeyPatch) -> None:
    import app.api.main as api

    from analyst.retrieval import catalogue

    calls: list[bool] = []
    monkeypatch.delenv("WARM_UP", raising=False)
    monkeypatch.setattr(catalogue, "warm_up", lambda: calls.append(True))
    with TestClient(api.app) as client:  # the context runs the start-up (lifespan)
        assert calls == [True]
        assert client.get("/api/status").json()["retrieval"] == "hybrid"


def test_a_failed_warm_up_falls_back_and_the_server_still_starts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import app.api.main as api

    from analyst.retrieval import catalogue

    def broken() -> None:
        raise OSError("model not downloadable")

    monkeypatch.delenv("WARM_UP", raising=False)
    monkeypatch.setattr(catalogue, "warm_up", broken)
    with TestClient(api.app) as client:
        assert client.get("/api/status").json()["retrieval"] == "lexical (OSError)"
        assert client.get("/api/healthz").status_code == 200


def test_warm_up_can_be_switched_off(monkeypatch: pytest.MonkeyPatch) -> None:
    import app.api.main as api

    from analyst.retrieval import catalogue

    monkeypatch.setenv("WARM_UP", "0")
    monkeypatch.setattr(catalogue, "warm_up", lambda: pytest.fail("warm-up ran"))
    with TestClient(api.app) as client:
        assert client.get("/api/status").json()["retrieval"].startswith("not warmed up")
