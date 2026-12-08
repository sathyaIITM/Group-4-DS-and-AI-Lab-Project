"""Evidence and Data Provenance Report (Milestone 6, items P1-P8; T2 tasks B7 and B8).

Graph runs use the stub nodes for routing, intent, coverage and the decisions, and the real tool
nodes for validation, execution, derivations, result checks and the number check, on the
published PLFS table (State unemployment rate, usual status). No model is called.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import pytest

from analyst.agents.graph import invoke_graph
from analyst.agents.state import AnalystState, RunConfig
from analyst.contracts import InterpretationPlan, SqlAttempt
from analyst.contracts.common import CellRef, IndicatorRef, PeriodWindow, Place
from analyst.contracts.intent import DerivationRequest
from analyst.contracts.narration import Claim, Narration, NumberRef
from analyst.evidence import provenance as prov
from analyst.evidence.provenance import (
    build_comparison,
    comparison_query,
    needs_comparison,
    render_markdown,
    sql_filters,
)
from analyst.tools.sql_runner import ReadOnlyDatabase, SqlRejectedError

ROOT = Path(__file__).resolve().parents[1]
PLFS = "plfs_state_ur_usual_status"
PARQUET = ROOT / "data" / "processed" / f"obs_{PLFS}.parquet"
needs_data = pytest.mark.skipif(not PARQUET.exists(), reason="published PLFS table not present")

UR = IndicatorRef(indicator_id="ur_usual_ps_ss", label="Unemployment rate", unit="percent")


def _year(label: str, start: int) -> PeriodWindow:
    return PeriodWindow(
        requested=label,
        type="survey_year",
        label=label,
        start=date(start, 7, 1),
        end=date(start + 1, 6, 30),
    )


def _kerala() -> Place:
    return Place(
        requested="Kerala", level="state", code="state:kerala", name="Kerala", match="exact"
    )


def _plan(**changes: Any) -> InterpretationPlan:
    fields: dict[str, Any] = {
        "dataset_id": PLFS,
        "obs_table": f"obs_{PLFS}",
        "dataset_version": "v1",
        "indicators": [UR],
        "places": [_kerala()],
        "all_places_level": None,
        "periods": [_year("2021-22", 2021)],
        "categories": {},
        "operation": "lookup",
        "order": None,
        "limit": None,
        "derivations": [],
        "exclude_total_rows": True,
        "assumptions": [],
        "unresolved": [],
    }
    fields.update(changes)
    return InterpretationPlan.model_validate(fields)


LOOKUP_SQL = (
    f"SELECT geo_name, period_label, value FROM obs_{PLFS} WHERE indicator_id = 'ur_usual_ps_ss' "
    "AND geo_code = 'state:kerala' AND period_label = '2021-22'"
)
RANKING_SQL = (
    f"SELECT geo_name, period_label, value FROM obs_{PLFS} WHERE indicator_id = 'ur_usual_ps_ss' "
    "AND geo_level = 'state' AND period_label = '2021-22' ORDER BY value DESC NULLS LAST LIMIT 1"
)
CHANGE_SQL = (
    f"SELECT geo_name, period_label, value FROM obs_{PLFS} WHERE indicator_id = 'ur_usual_ps_ss' "
    "AND geo_code = 'state:kerala' AND period_label IN ('2018-19', '2021-22') "
    "ORDER BY period_start"
)


def _narration(text: str) -> dict[str, Any]:
    return {
        "narration": [
            Narration(
                attempt=1,
                text=text,
                claims=[
                    Claim(
                        text=text,
                        numbers=[
                            NumberRef(
                                text="x", cell=CellRef(row=0, column="value"), derived_id=None
                            )
                        ],
                    )
                ],
            )
        ]
    }


def _run(plan: InterpretationPlan, sql: str, narrate: Any, question: str) -> AnalystState:
    from analyst.agents.model_nodes import live_tool_nodes

    tools = live_tool_nodes()

    def resolve(state: AnalystState) -> dict[str, Any]:
        return {"plan": plan}

    def generate(state: AnalystState) -> dict[str, Any]:
        attempt = SqlAttempt(
            attempt=len(state.sql) + 1,
            kind="generate",
            sql=sql,
            statement="Test query",
            valid=True,
            error=None,
            executed_ms=None,
        )
        return {"sql": [attempt], "counters": state.counters.bumped("sql_generations")}

    overrides = {
        "resolve_places_periods_units": resolve,
        "generate_sql_with_hosted_llm": generate,
        "validate_sql_with_sqlglot": tools["validate_sql_with_sqlglot"],
        "execute_read_only_duckdb": tools["execute_read_only_duckdb"],
        "compute_derivations": tools["compute_derivations"],
        "deterministic_result_checks": tools["deterministic_result_checks"],
        "narrate_from_result_only": narrate,
        "verify_numbers_deterministically": tools["verify_numbers_deterministically"],
    }
    state = AnalystState(run_id="prov1", question=question, config=RunConfig())
    return invoke_graph(state, overrides=overrides)


# Graph runs (B7, P1-P5, P7).


@needs_data
@pytest.mark.usefixtures("agent_cwd")
def test_an_answered_lookup_carries_a_full_report() -> None:
    def narrate(state: AnalystState) -> dict[str, Any]:
        value = state.result.rows[0][2] if state.result else None
        return _narration(f"The unemployment rate in Kerala in 2021-22 was {value} per cent.")

    state = _run(_plan(), LOOKUP_SQL, narrate, "Unemployment rate in Kerala in 2021-22?")
    assert state.outcome == "answered"
    report = state.provenance
    assert report is not None
    # P1: from the catalogue.
    assert report.source.dataset_id == PLFS and report.source.obs_table == f"obs_{PLFS}"
    assert len(report.source.raw_sha256) == 64 and report.source.retrieved != "unknown"
    # P2: from the plan.
    assert [p.name for p in report.scope.places] == ["Kerala"]
    assert [w.label for w in report.scope.periods] == ["2021-22"]
    assert report.scope.indicators[0].indicator_id == "ur_usual_ps_ss"
    # P3: the WHERE conditions of the executed query.
    assert {f.column for f in report.filters} == {"indicator_id", "geo_code", "period_label"}
    # P4: the executed SQL and its rows.
    assert report.result.sql == LOOKUP_SQL and report.result.row_count == 1
    # P5: flags of the rows the plan covers.
    assert report.quality.summary is not None and report.quality.summary.rows_used == 1
    # P7: the narrated number traced to its cell; no comparison for a lookup.
    assert report.numbers is not None and report.numbers.traced == 1 and report.numbers.all_traced
    assert report.comparison is None
    assert report.gaps == []


@needs_data
@pytest.mark.usefixtures("agent_cwd")
def test_a_ranking_carries_the_state_wise_comparison_table() -> None:
    plan = _plan(places=[], all_places_level="state", operation="ranking", order="desc", limit=1)

    def narrate(state: AnalystState) -> dict[str, Any]:
        name, _, value = state.result.rows[0] if state.result else ("", "", None)
        return _narration(
            f"{name} had the highest unemployment rate in 2021-22, at {value} per cent."
        )

    state = _run(plan, RANKING_SQL, narrate, "Which State had the highest unemployment in 2021-22?")
    assert state.outcome == "answered"
    report = state.provenance
    assert report is not None and report.comparison is not None
    table = report.comparison
    assert table.dimension == "geo_name"
    assert table.row_count > 30  # every State and Union Territory of the survey year
    top = table.rows[0][table.columns.index("geo_name")]
    assert top == state.result.rows[0][0]  # type: ignore[union-attr]
    assert table.in_answer[0] and sum(table.in_answer) == 1
    assert report.calculation.order_by and report.calculation.limit == 1


@needs_data
@pytest.mark.usefixtures("agent_cwd")
def test_a_derived_change_carries_its_formula_and_input_cells() -> None:
    plan = _plan(
        periods=[_year("2018-19", 2018), _year("2021-22", 2021)],
        operation="change",
        derivations=[
            DerivationRequest(
                op="pct_change", args={"from_period": "2018-19", "to_period": "2021-22"}
            )
        ],
    )

    def narrate(state: AnalystState) -> dict[str, Any]:
        derived = state.derived[0].output if state.derived else None
        return _narration(f"Unemployment in Kerala rose by {derived}% from 2018-19 to 2021-22.")

    state = _run(plan, CHANGE_SQL, narrate, "By what percentage did unemployment in Kerala change?")
    report = state.provenance
    assert report is not None
    [step] = report.calculation.derived
    assert step.op == "pct_change" and step.formula == prov.FORMULAS["pct_change"]
    assert [cell.value for cell in step.inputs] == [9.0, 9.6]
    assert "2018-19" in step.inputs[0].label and step.output is not None
    assert report.numbers is not None and report.numbers.all_traced
    markdown = render_markdown(report)
    assert "(B - A) / A x 100" in markdown and "## Query and result (P4)" in markdown


@pytest.mark.usefixtures("agent_cwd")
def test_the_stub_answer_has_a_report() -> None:
    state = invoke_graph(AnalystState(run_id="r1", question="Rain in Kerala in 2010?"))
    assert state.outcome == "answered"
    assert state.provenance is not None and state.plan is not None
    assert state.provenance.source.dataset_id == state.plan.dataset_id
    assert state.provenance.result.sql == state.result.sql  # type: ignore[union-attr]


def test_a_part_that_cannot_be_built_is_a_gap_not_a_failure(tmp_path: Path) -> None:
    """P5 and P6 need the data; without the table they are listed as gaps."""
    from datetime import UTC, datetime

    from analyst.contracts import CheckReport, EvidenceBundle, QueryResult
    from analyst.contracts.results import ColumnSpec

    plan = _plan(dataset_id="absent", obs_table="obs_absent", operation="ranking", order="desc")
    bundle = EvidenceBundle(
        evidence_id="ev_x",
        run_id="x",
        question="Which State was highest?",
        plan=plan,
        sources=[],
        sql="SELECT 1 AS value",
        statement="",
        result=QueryResult(
            sql="SELECT 1 AS value",
            columns=[ColumnSpec(name="value", type="DOUBLE")],
            rows=[[1.0]],
            row_count=1,
            truncated=False,
            dataset_versions={},
            exec_ms=0,
        ),
        derived=[],
        checks=CheckReport(outcomes=[], verdict="pass", caveats=[], retry_hint=None),
        assumptions=[],
        caveats=[],
        config_digest="d",
        contract_version="1",
        created_at=datetime.now(UTC),
    )
    report = prov.build_provenance(bundle, None, {}, processed=tmp_path)
    assert report.source.title == "unknown" and report.comparison is None
    assert [g.split(":")[0] for g in report.gaps] == [
        "quality summary not built",
        "comparison table not built",
        "number trace not available",
    ]


@pytest.mark.usefixtures("agent_cwd")
def test_turns_without_an_answer_have_no_report() -> None:
    state = invoke_graph(
        AnalystState(
            run_id="r2",
            question="Rain in Kerala?",
            config=RunConfig(stub_script={"decide_answer_or_abstain": ["abstain"]}),
        )
    )
    assert state.outcome == "abstained" and state.provenance is None


# Units: filters, comparison query and guard (P3, P6, P8).


def test_where_conditions_are_read_from_the_sql() -> None:
    filters = sql_filters(
        "SELECT geo_name, value FROM obs_t WHERE indicator_id = 'ur' AND geo_level = 'state' "
        "AND period_start BETWEEN DATE '2021-07-01' AND DATE '2022-06-30' "
        "AND sector IN ('rural', 'urban') AND NOT coalesce(is_total_row, FALSE) "
        "AND value IS NOT NULL"
    )
    by_column = {f.column: f for f in filters}
    assert by_column["indicator_id"].operator == "=" and by_column["indicator_id"].values == ["ur"]
    assert by_column["sector"].operator == "IN" and by_column["sector"].values == ["rural", "urban"]
    assert by_column["period_start"].operator == "BETWEEN"
    assert any(f.operator == "condition" and "is_total_row" in f.text for f in filters)
    assert sql_filters("not sql at all (") == []


COLUMNS = {
    "geo_name", "geo_level", "geo_code", "period_label", "period_start", "indicator_id",
    "value", "quality_flag", "is_total_row", "sector",
}  # fmt: skip


def test_the_comparison_query_takes_every_place_of_the_level() -> None:
    plan = _plan(operation="ranking", order="desc", limit=1)  # one place named: still every State
    sql, dimension = comparison_query(plan, COLUMNS)
    assert dimension == "geo_name"
    assert "geo_level = 'state'" in sql and "geo_code" not in sql.split("WHERE")[1]
    assert "indicator_id IN ('ur_usual_ps_ss')" in sql
    assert "ORDER BY value DESC" in sql and "NOT coalesce(is_total_row, FALSE)" in sql


def test_the_comparison_dimension_is_a_group_or_a_period_when_one_place_is_named() -> None:
    groups = _plan(operation="comparison", categories={"sector": ["rural", "urban"]})
    sql, dimension = comparison_query(groups, COLUMNS)
    assert dimension == "sector" and "geo_code IN ('state:kerala')" in sql
    assert "sector IN" not in sql  # the compared groups are all shown
    years = _plan(operation="comparison", periods=[_year("2018-19", 2018), _year("2021-22", 2021)])
    assert comparison_query(years, COLUMNS)[1] == "period_label"


def test_comparison_is_asked_for_rankings_comparisons_and_superlatives() -> None:
    assert needs_comparison(_plan(operation="ranking"), "q")
    assert needs_comparison(_plan(), "Did Kerala have the highest rate?")
    assert not needs_comparison(_plan(), "Unemployment rate in Kerala in 2021-22?")


def test_the_comparison_query_goes_through_the_sql_guard(tmp_path: Path) -> None:
    import pandas as pd

    parquet = tmp_path / "obs_demo.parquet"
    pd.DataFrame(
        {
            "geo_name": ["A", "B", "C"],
            "geo_level": ["state"] * 3,
            "geo_code": ["state:a", "state:b", "state:c"],
            "indicator_id": ["ur"] * 3,
            "value": [3.0, 9.0, None],
            "quality_flag": ["reported", "reported", "missing_in_source"],
        }
    ).to_parquet(parquet)
    plan = _plan(
        dataset_id="demo",
        obs_table="obs_demo",
        indicators=[IndicatorRef(indicator_id="ur", label="UR", unit="percent")],
        places=[],
        periods=[],
        all_places_level="state",
        operation="ranking",
        order="desc",
    )
    database = ReadOnlyDatabase({"obs_demo": parquet})
    try:
        table = build_comparison(plan, [["B", 9.0]], database)
        assert [row[0] for row in table.rows] == ["B", "A", "C"]  # missing value last, kept
        assert table.in_answer == [True, False, False]
        with pytest.raises(SqlRejectedError):
            database.run("SELECT * FROM read_parquet('x.parquet')")
    finally:
        database.close()
    with pytest.raises(ValueError, match="invalid observation table"):
        comparison_query(plan.model_copy(update={"obs_table": "obs_x; DROP"}), COLUMNS)


def test_no_language_model_is_used(monkeypatch: pytest.MonkeyPatch) -> None:
    """P8: the builder imports no model client and its module names none."""
    source = Path(prov.__file__).read_text(encoding="utf-8")
    for name in ("analyst.inference", "llm", "vertex", "genai", "jev", "kev"):
        assert f"import {name}" not in source and f"from {name}" not in source
        assert f"analyst.{name}" not in source


# API (P4 to the user): the reply carries the report and its Markdown.


@needs_data
@pytest.mark.usefixtures("agent_cwd")
def test_the_api_reply_carries_the_report() -> None:
    from app.api.main import reply_payload

    def narrate(state: AnalystState) -> dict[str, Any]:
        value = state.result.rows[0][2] if state.result else None
        return _narration(f"The unemployment rate in Kerala in 2021-22 was {value} per cent.")

    state = _run(_plan(), LOOKUP_SQL, narrate, "Unemployment rate in Kerala in 2021-22?")
    payload = reply_payload(state)
    assert payload["provenance"]["source"]["dataset_id"] == PLFS
    assert payload["provenance"]["result"]["sql"] == LOOKUP_SQL
    assert payload["provenance_markdown"].startswith("# Evidence and data provenance")


# P9: the demonstration summary from saved run records.


def _demo_script() -> Any:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "m6_provenance_demo", ROOT / "scripts" / "m6_provenance_demo.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_demonstration_summary_counts_traces_flags_and_gaps() -> None:
    demo = _demo_script()
    item = {
        "id": "prov-x",
        "category": "missing_data",
        "expected_action": "answer",
        "expected_flags": {"reported": 2, "missing_in_source": 1},
        "expected_gap": "2019-04",
    }
    record = {
        "outcome": "answered",
        "response": "April 2019 is not in the table.",
        "provenance": {
            "numbers": {"traced": 2, "untraced": 1},
            "quality": {
                "summary": {
                    "flag_counts": {"reported": 2, "missing_in_source": 1},
                    "missing_months": ["2019-04"],
                }
            },
            "comparison": None,
            "gaps": [],
        },
    }
    row = demo.item_row(item, record)
    assert row["action_ok"] and row["flags_ok"] and row["gap_named"]
    totals = demo.summarise([row, demo.item_row({**item, "id": "prov-y"}, None)])["overall"]
    assert totals["run"] == 1 and totals["share_traced"] == round(2 / 3, 3)
    assert totals["flags_ok"] == "1/1" and totals["gaps_named"] == "1/1"
