"""Tests for the deterministic claim-support and intent checks (objective O2, v5)."""

from __future__ import annotations

from datetime import date

from analyst.tools.claims import check_claims

COLUMNS = ["geo_name", "period_label", "indicator_id", "value", "unit"]
RANKING = [
    ["Nagaland", "2020-21", "ur", 19.2, "percent"],
    ["Lakshadweep", "2020-21", "ur", 13.4, "percent"],
    ["Goa", "2020-21", "ur", 10.5, "percent"],
    ["Gujarat", "2020-21", "ur", 2.2, "percent"],
]
SERIES = [
    ["Kerala", "2018-19", "ur", 9.0, "percent"],
    ["Kerala", "2019-20", "ur", 10.0, "percent"],
    ["Kerala", "2020-21", "ur", 10.1, "percent"],
]
PLFS_2020 = [(date(2020, 7, 1), date(2021, 6, 30))]
SERIES_PERIODS = [(date(2018, 7, 1), date(2021, 6, 30))]


def test_true_superlative_is_supported() -> None:
    report = check_claims("Nagaland had the highest rate, 19.2%.", COLUMNS, RANKING)
    assert report.claims_supported and report.score == 1.0


def test_false_superlative_is_flagged() -> None:
    report = check_claims("Goa had the highest unemployment rate.", COLUMNS, RANKING)
    assert not report.claims_supported
    assert "highest" in report.unsupported_claims[0]


def test_lowest_and_highest_in_one_sentence() -> None:
    text = "Nagaland had the highest rate and Gujarat the lowest."
    assert check_claims(text, COLUMNS, RANKING).claims_supported
    text = "Nagaland had the highest rate and Goa the lowest."
    assert not check_claims(text, COLUMNS, RANKING).claims_supported


def test_top_three_list_led_by_the_maximum() -> None:
    text = "The top three were Nagaland (19.2), Lakshadweep (13.4) and Goa (10.5)."
    assert check_claims(text, COLUMNS, RANKING).claims_supported


def test_direction_of_a_series() -> None:
    assert check_claims("Kerala's rate rose to 10.1%.", COLUMNS, SERIES).claims_supported
    report = check_claims("Kerala's rate fell to 10.1%.", COLUMNS, SERIES)
    assert not report.claims_supported and "fall" in report.unsupported_claims[0]


def test_direction_uses_the_periods_the_sentence_names() -> None:
    text = "From 2018-19 to 2019-20 the rate increased."
    assert check_claims(text, COLUMNS, SERIES, plan_periods=SERIES_PERIODS).claims_supported


def test_comparative_between_two_places() -> None:
    assert check_claims("Goa was higher than Gujarat.", COLUMNS, RANKING).claims_supported
    assert not check_claims("Gujarat was higher than Goa.", COLUMNS, RANKING).claims_supported


def test_place_outside_the_plan_and_result_is_misaligned() -> None:
    report = check_claims(
        "Kerala had 19.2%.", COLUMNS, RANKING[:1], plan_places=["Nagaland"], plan_periods=PLFS_2020
    )
    assert not report.intent_aligned and report.misaligned_slots == ["place"]


def test_former_name_through_the_alias_file_is_aligned() -> None:
    rows = [["Orissa", "2016-09", "rainfall_mm", 266.2, "mm"]]
    report = check_claims(
        "Rainfall in Odisha (Orissa in the table) was 266.2 mm.",
        COLUMNS,
        rows,
        plan_places=["Orissa"],
    )
    assert report.intent_aligned


def test_year_outside_the_plan_and_result_is_misaligned() -> None:
    report = check_claims(
        "In 2017-18 Nagaland had 19.2%.", COLUMNS, RANKING, plan_periods=PLFS_2020
    )
    assert report.misaligned_slots == ["period"]


def test_values_and_quoted_title_years_are_not_periods() -> None:
    rows = [["India", "2020-21", "msp", 1975.0, "INR_per_quintal"]]
    text = (
        "The MSP of wheat was 1975.0 in 2020-21, according to Minimum support prices of 24 "
        "crops, India, 2013-14 to 2024-25. CPI base 2012 = 100 is not used here."
    )
    report = check_claims(
        text,
        COLUMNS,
        rows,
        plan_periods=PLFS_2020,
        descriptors=["Minimum support prices of 24 crops, India, 2013-14 to 2024-25"],
    )
    assert report.intent_aligned


def test_undecidable_checks_are_not_counted() -> None:
    report = check_claims("The value was 3.", ["value"], [[3.0]])
    assert report.decided == 0 and report.score is None and report.claims_supported


# --- Graph node -------------------------------------------------------------------------------


def _node_state(version: str, text: str):  # type: ignore[no-untyped-def]
    from analyst.agents.state import AnalystState, RunConfig
    from analyst.agents.stubs import stub_plan
    from analyst.contracts import Narration
    from analyst.contracts.results import QueryResult

    result = QueryResult.model_validate(
        {
            "sql": "SELECT 1",
            "columns": [{"name": n, "type": "VARCHAR"} for n in ("geo_name", "period_label")]
            + [{"name": "value", "type": "DOUBLE"}],
            "rows": [["Goa", "2010", 10.5], ["Gujarat", "2010", 2.2]],
            "row_count": 2,
            "truncated": False,
            "dataset_versions": {"demo": "v1"},
            "exec_ms": 1,
        }
    )
    return AnalystState(
        config=RunConfig(version=version),
        plan=stub_plan("demo"),
        result=result,
        narration=[Narration(attempt=1, text=text, claims=[])],
    )


def _claim_node():  # type: ignore[no-untyped-def]
    from analyst.agents.tool_nodes import ToolNodeDependencies, make_tool_nodes

    nodes = make_tool_nodes(ToolNodeDependencies({}, {}, lambda _d: None))  # type: ignore[arg-type,return-value]
    return nodes["verify_claim_support_and_intent"]


def test_node_checks_claims_from_v5() -> None:
    update = _claim_node()(_node_state("v5", "Gujarat had the highest value in 2010."))
    verification = update["verification"]
    assert verification.claims_supported is False and verification.skipped_reason is None
    update = _claim_node()(_node_state("v5", "Goa had the highest value in 2010."))
    assert update["verification"].claims_supported is True


def test_node_skips_before_v5_so_milestone_5_versions_are_unchanged() -> None:
    update = _claim_node()(_node_state("v4", "Gujarat had the highest value in 2010."))
    assert update["verification"].skipped_reason == "version"
    assert update["verification"].claims_supported is None


def test_sub_division_answer_may_name_the_states_it_covers() -> None:
    rows = [["Konkan & Goa", "2016", "rainfall_mm", 3663.9, "mm"]]
    text = "Konkan & Goa had 3663.9 mm; the sub-division also covers Maharashtra."
    assert check_claims(text, COLUMNS, rows, plan_places=["Konkan & Goa"]).intent_aligned


def test_district_answer_may_name_its_state() -> None:
    rows = [["Pratapgarh", "2019-2021", "lit", 55.4, "percent"]]
    text = "In Pratapgarh (Rajasthan) the share was 55.4%."
    report = check_claims(text, COLUMNS, rows, plan_places=["Pratapgarh"])
    assert not report.intent_aligned
    report = check_claims(
        text, COLUMNS, rows, plan_places=["Pratapgarh"], plan_states=["Rajasthan"]
    )
    assert report.intent_aligned


def test_coverage_range_of_the_table_is_not_a_period_claim() -> None:
    rows = [["Konkan & Goa", "2005-07", "rainfall_mm", 1340.9, "mm"]]
    text = "In July 2005, per the sub-divisional rainfall, 1901-2017, Konkan & Goa had 1340.9 mm."
    windows = [(date(2005, 7, 1), date(2005, 7, 31))]
    assert not check_claims(text, COLUMNS, rows, plan_periods=windows).intent_aligned
    report = check_claims(text, COLUMNS, rows, plan_periods=windows, descriptors=["1901-2017"])
    assert report.intent_aligned


def test_minimum_support_price_is_not_a_superlative() -> None:
    text = "The minimum support price was higher for Goa than the rest."
    assert check_claims(text, COLUMNS, RANKING).decided == 1  # the place check only
