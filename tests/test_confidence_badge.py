"""Tests for the confidence badge rules and its calibration helpers (Milestone 6, R6)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from analyst.tools.confidence import (
    BadgeInputs,
    asks_for_change,
    asks_for_ranking,
    assign_badge,
    badge_probability,
    expected_calibration_error,
    flagged_row_count,
    lowest_probability,
    states_direction,
)


def test_clean_answer_is_verified() -> None:
    badge, reasons = assign_badge(BadgeInputs(numbers_traced=True, claims_supported=True))
    assert badge == "verified" and reasons


@pytest.mark.parametrize(
    "inputs",
    [
        BadgeInputs(numbers_traced=False),
        BadgeInputs(numbers_traced=True, claims_supported=False),
        BadgeInputs(numbers_traced=True, intent_aligned=False),
        BadgeInputs(numbers_traced=True, change_unanswered=True),
    ],
)
def test_failed_check_is_not_verified(inputs: BadgeInputs) -> None:
    assert assign_badge(inputs)[0] == "not_verified"


@pytest.mark.parametrize(
    "inputs",
    [
        BadgeInputs(numbers_traced=True, flagged_rows=2),
        BadgeInputs(numbers_traced=True, check_caveats=1),
        BadgeInputs(numbers_traced=True, assumptions=1),
        BadgeInputs(numbers_traced=True, lowest_decision_probability=0.6),
        BadgeInputs(numbers_traced=True, follow_up=True),
        BadgeInputs(numbers_traced=True, ranking_single_row=True),
    ],
)
def test_caveats(inputs: BadgeInputs) -> None:
    badge, reasons = assign_badge(inputs)
    assert badge == "verified_with_caveats" and len(reasons) == 1


def test_confident_decision_is_no_caveat() -> None:
    inputs = BadgeInputs(numbers_traced=True, lowest_decision_probability=0.95)
    assert assign_badge(inputs)[0] == "verified"


def test_question_and_answer_words() -> None:
    assert asks_for_change("How much did it change between those two years?")
    assert asks_for_change("What was CPI inflation in 2020?")
    assert not asks_for_change("How much rain fell in Odisha in September 2016?")
    assert asks_for_ranking("Richest state by per-capita GSDP, 2022-23?")
    assert not asks_for_ranking("Rainfall in Kerala in 2015")
    assert states_direction("The area changed by -1.56 percent.")
    assert states_direction("It fell from 9% to 8%.")
    assert not states_direction("It was 1975.0 in 2020-21 and 2015.0 in 2021-22.")


def test_flagged_rows_and_lowest_probability() -> None:
    columns = ["geo_name", "value", "quality_flag"]
    rows = [["A", 1.0, "reported"], ["B", None, "suppressed"], ["C", 2.0, "low_sample_estimate"]]
    assert flagged_row_count(columns, rows) == 2
    assert flagged_row_count(["value"], [[1.0]]) == 0
    decisions = [{"probabilities": {"a": 0.9, "b": 0.1}}, {"probabilities": {"x": 0.55}}]
    assert lowest_probability(decisions) == 0.55
    assert lowest_probability([]) is None


def test_ece_with_one_bin_per_badge() -> None:
    # Bin 0.9: 2 of 2 correct (error 0.1); bin 0.5: 0 of 2 correct (error 0.5); equal weights.
    assert expected_calibration_error([0.9, 0.9, 0.5, 0.5], [True, True, False, False]) == 0.3


def test_badge_probability_reads_the_fitted_table(tmp_path: Path) -> None:
    table = tmp_path / "badge.json"
    table.write_text(json.dumps({"probability": {"verified": 0.98}}))
    assert badge_probability("verified", table) == 0.98
    assert badge_probability("not_verified", table) is None
    assert badge_probability("verified", tmp_path / "absent.json") is None


def test_api_shows_a_label_and_reasons_but_no_probability() -> None:
    from app.api.main import badge_display

    from analyst.agents.state import AnalystState, RunConfig
    from analyst.contracts import ConfidenceResult, NumberCheck

    confidence = ConfidenceResult(probability=0.9, badge="verified", inputs={})
    numbers = NumberCheck(passed=True, matched=[], unmatched=[], unit_or_direction_errors=[])
    state = AnalystState(
        config=RunConfig(version="v5"), confidence=confidence, number_check=numbers
    )
    shown = badge_display(state)
    assert shown["badge_label"] == "Checks passed" and shown["badge_reasons"]
    assert "probability" not in " ".join(shown)
    earlier = AnalystState(config=RunConfig(version="v4"), confidence=confidence)
    assert badge_display(earlier) == {"badge_label": None, "badge_reasons": []}
