"""Milestone 6 fixes after the R10 development run (9 Dec 2026): year-on-year inflation reads
the base period (fix 3)."""

from __future__ import annotations

from typing import Any

import pytest

from analyst.agents.tool_nodes import _year_on_year_base
from analyst.contracts import QueryIntent
from analyst.tools.periods import year_earlier


@pytest.mark.parametrize(
    ("mention", "expected"),
    [
        ("October 2022", "October 2021"),
        ("Oct 2022", "Oct 2021"),
        ("2022-10", "2021-10"),
        ("2022", "2021"),
        ("2022-23", "2021-22"),
        ("2019-20", "2018-19"),
        ("the lockdown", None),
    ],
)
def test_the_same_period_a_year_earlier(mention: str, expected: str | None) -> None:
    assert year_earlier(mention) == expected


def _intent(derivations: list[dict[str, Any]], periods: list[str]) -> QueryIntent:
    return QueryIntent.model_validate(
        {
            "action": "answer",
            "dataset_id": "cpi_all_india",
            "indicator_ids": ["cpi_general_index"],
            "place_mentions": ["India"],
            "all_places_level": None,
            "period_mentions": periods,
            "categories": {},
            "operation": "lookup",
            "order": None,
            "limit": None,
            "derivations": derivations,
            "changed_slots": [],
            "reason": None,
        }
    )


def test_inflation_named_by_one_period_reads_the_same_month_a_year_earlier() -> None:
    intent = _intent(
        [{"op": "inflation_from_index", "args": {"period": "October 2022"}}], ["October 2022"]
    )
    reviewed = _year_on_year_base(intent)
    assert reviewed.period_mentions == ["October 2022", "October 2021"]
    [request] = reviewed.derivations
    assert request.args["from_period"] == "October 2021"
    assert request.args["to_period"] == "October 2022"


def test_inflation_without_arguments_uses_the_only_period() -> None:
    intent = _intent([{"op": "inflation_from_index", "args": {}}], ["June 2023"])
    reviewed = _year_on_year_base(intent)
    assert reviewed.period_mentions == ["June 2023", "June 2022"]


def test_inflation_with_both_periods_and_other_derivations_are_unchanged() -> None:
    both = _intent(
        [
            {
                "op": "inflation_from_index",
                "args": {"from_period": "March 2020", "to_period": "March 2021"},
            }
        ],
        ["March 2020", "March 2021"],
    )
    assert _year_on_year_base(both) == both
    growth = _intent([{"op": "pct_change", "args": {"period": "2022"}}], ["2022"])
    assert _year_on_year_base(growth) == growth


# Fix 4: bale units and indicators the source does not report.


def test_the_weight_in_a_bale_unit_name_is_not_a_claim() -> None:
    from analyst.tools.numbers import verify_numbers

    text = "Bhavnagar produced 505500.0 bales of 170 kg of cotton in 2012-13."
    assert verify_numbers(text, [505500.0]).passed
    assert verify_numbers(
        "Murshidabad produced 2,286,243 bales (180 kg) of jute.", [2286243]
    ).passed
    # A weight stated as a measurement is still checked.
    assert not verify_numbers("Each farm produced 170 kg of cotton.", [505500.0]).passed


def _result(sql: str, ids: list[str]) -> Any:
    from analyst.contracts.results import ColumnSpec, QueryResult

    return QueryResult(
        sql=sql,
        columns=[
            ColumnSpec(name="indicator_id", type="VARCHAR"),
            ColumnSpec(name="value", type="DOUBLE"),
        ],
        rows=[[i, 1.0] for i in ids],
        row_count=len(ids),
        truncated=False,
        dataset_versions={"obs_crop": "v1"},
        exec_ms=0,
    )


def _crop_plan() -> Any:
    from analyst.agents.stubs import stub_plan
    from analyst.contracts.common import IndicatorRef

    indicators = [
        IndicatorRef(indicator_id="crop_production", label="Production of the crop", unit="tonne"),
        IndicatorRef(
            indicator_id="crop_production_bales_180kg",
            label="Production of the crop, bales of 180 kg",
            unit="bale_180kg",
        ),
    ]
    return stub_plan("crop").model_copy(update={"indicators": indicators})


def test_an_indicator_asked_for_but_not_published_is_a_caveat_not_a_fault() -> None:
    from analyst.tools.checks import run_result_checks

    sql = (
        "SELECT indicator_id, value FROM obs_crop WHERE indicator_id IN "
        "('crop_production', 'crop_production_bales_180kg')"
    )
    report = run_result_checks(_crop_plan(), _result(sql, ["crop_production_bales_180kg"]))
    check = next(o for o in report.outcomes if o.name == "requested_indicators")
    assert check.passed
    assert any(c.code == "indicator_not_reported" for c in report.caveats)


def test_an_indicator_the_query_left_out_is_still_a_query_fault() -> None:
    from analyst.tools.checks import run_result_checks

    sql = "SELECT indicator_id, value FROM obs_crop WHERE indicator_id = 'crop_production_bales_180kg'"
    report = run_result_checks(_crop_plan(), _result(sql, ["crop_production_bales_180kg"]))
    check = next(o for o in report.outcomes if o.name == "requested_indicators")
    assert not check.passed and check.failure_class == "query_fault"


def test_a_region_member_named_in_the_plan_note_is_not_a_misaligned_place() -> None:
    from analyst.tools.claims import check_claims

    note = (
        "Hindi-speaking States is read as Hindi-speaking States (Region A): Bihar, Haryana, Delhi."
        " The table has no rows for Delhi."
    )
    narration = "Per capita GSDP in 2022-23: Bihar 59,244 and Haryana 329,777; Delhi has no row."
    columns = ["geo_name", "period_label", "value"]
    rows = [["Bihar", "2022-23", 59244.0], ["Haryana", "2022-23", 329777.0]]
    with_note = check_claims(
        narration, columns, rows, plan_places=["Bihar", "Haryana"], descriptors=[note]
    )
    assert with_note.intent_aligned
    without = check_claims(narration, columns, rows, plan_places=["Bihar", "Haryana"])
    assert not without.intent_aligned  # a place nothing accounts for is still flagged
