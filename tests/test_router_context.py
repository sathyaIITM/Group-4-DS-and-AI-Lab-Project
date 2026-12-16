"""The router sees the earlier request and tool on a follow-up, in Kev's training format, and the
run log keeps the state the router saw (backlog of 14 Dec 2026)."""

from __future__ import annotations

import sqlite3

import pytest

from analyst.agents.model_nodes import router_context
from analyst.agents.runlog import RunLogger
from analyst.agents.state import AnalystState
from analyst.agents.stubs import stub_plan, stub_routing
from analyst.contracts import CheckReport, ColumnSpec, IndicatorRef, QueryResult
from analyst.contracts.common import PeriodWindow, Place
from analyst.decisions.kev_questions import render_context
from analyst.decisions.router import build_state
from analyst.tools.evidence import EvidenceStore, build_evidence


def _stored_result(question: str = "Unemployment rate in Kerala, 2017-18 to 2021-22") -> str:
    """Store the evidence of an earlier answer (Kerala, five survey years) and return its id."""
    periods = ["2017-18", "2018-19", "2019-20", "2020-21", "2021-22"]
    plan = stub_plan("plfs_state_ur_usual_status").model_copy(
        update={
            "operation": "trend",
            "indicators": [
                IndicatorRef(indicator_id="ur", label="Unemployment rate3 (%)", unit="percent")
            ],
            "places": [
                Place(requested="Kerala", level="state", code="32", name="Kerala", match="exact")
            ],
            "periods": [
                PeriodWindow(
                    requested=p,
                    type="survey_year",
                    label=p,
                    start=f"{p[:4]}-07-01",
                    end=f"{int(p[:4]) + 1}-06-30",
                )
                for p in periods
            ],
        }
    )
    result = QueryResult(
        sql="SELECT period_label, value FROM obs",
        columns=[
            ColumnSpec(name="period_label", type="VARCHAR"),
            ColumnSpec(name="value", type="DOUBLE"),
        ],
        rows=[[p, 9.0] for p in periods],
        row_count=len(periods),
        truncated=False,
        dataset_versions={},
        exec_ms=1,
    )
    state = AnalystState(
        run_id="earlier",
        question=question,
        plan=plan,
        result=result,
        checks=CheckReport(outcomes=[], verdict="pass", caveats=[], retry_hint=None),
    )
    return EvidenceStore().put(build_evidence(state, {}))


def test_a_first_question_has_no_result() -> None:
    context = router_context(AnalystState(question="Rainfall in Kerala?"))
    assert render_context(context.has_result, context.prior_turn, context.previous_tool) == (
        "No result table yet."
    )


@pytest.mark.usefixtures("agent_cwd")
def test_a_follow_up_names_the_earlier_request_and_tool() -> None:
    ref = _stored_result()
    state = AnalystState(
        question="Plot it as a bar chart",
        prior_result_ref=ref,
        history=[
            {"question": "Unemployment rate in Kerala, 2017-18 to 2021-22", "outcome": "answered"}
        ],
    )
    context = router_context(state)
    assert render_context(context.has_result, context.prior_turn, context.previous_tool) == (
        "A result table is available. Previous request: The user asked for the unemployment "
        "rate in Kerala, 2017-18 to 2021-22; a 5-row result table was returned. "
        "Previous tool: run_sql."
    )


@pytest.mark.usefixtures("agent_cwd")
def test_after_a_chart_the_previous_tool_is_make_chart() -> None:
    state = AnalystState(
        question="Now as a line",
        prior_result_ref=_stored_result(),
        history=[{"question": "Plot it", "outcome": "charted"}],
    )
    assert router_context(state).previous_tool == "make_chart"


@pytest.mark.usefixtures("agent_cwd")
def test_a_missing_bundle_falls_back_to_the_last_question() -> None:
    state = AnalystState(
        question="And Bihar?",
        prior_result_ref="ev_gone",
        history=[{"question": "Rainfall in Kerala in 2010?", "outcome": "answered"}],
    )
    context = router_context(state)
    assert context.has_result
    assert context.prior_turn == "The user asked: Rainfall in Kerala in 2010?"
    assert context.previous_tool == "run_sql"


@pytest.mark.usefixtures("agent_cwd")
def test_the_run_log_keeps_the_state_the_router_saw() -> None:
    routing = stub_routing("make_chart", "labour")
    router_state = build_state("Plot it", router_context(AnalystState()), ["plfs | labour"])
    state = AnalystState(
        run_id="r-state",
        question="Plot it",
        routing=routing,
        router_state=router_state,
        decision_log=[routing.tool, routing.domain],
    )
    RunLogger().write_state(state)
    with sqlite3.connect("outputs/runs/runs.sqlite") as db:
        texts = [r[0] for r in db.execute("SELECT state_text FROM decisions ORDER BY seq")]
    assert len(texts) == 2
    assert all(t is not None and '"user_message":"Plot it"' in t for t in texts)
