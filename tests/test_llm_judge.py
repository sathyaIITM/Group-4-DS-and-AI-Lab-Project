"""LLM judge: it sees what the raters saw, keeps the scale rules and is adopted only when it agrees
with each rater at least as well as the raters agree with each other."""

from __future__ import annotations

import asyncio

import pytest

from analyst.evaluation import llm_judge
from analyst.inference.scripted import Counters, scripted_client

ROW = {
    "rating_id": "R001",
    "earlier_turns": "",
    "question": "Which State recorded the most violent crimes in 2022?",
    "outcome": "answered",
    "answer": "Uttar Pradesh, 52579 cases.",
    "tables_used": "ncrb_violent_crimes_state",
    "sql": "SELECT 1",
    "result_preview": "geo_name | value\nUttar Pradesh | 52579.0",
    "chart": "single_value (one value)",
    "accuracy_0_2": "2",
    "claims_supported_0_1": "1",
    "chart_appropriate_0_1": "1",
    "usefulness_0_2": "2",
    "note": "rater note",
}
GOOD = {
    "accuracy_0_2": 2,
    "claims_supported_0_1": 1,
    "chart_appropriate_0_1": 1,
    "usefulness_0_2": 2,
    "note": "The figure is in the result.",
}


def test_the_judge_never_sees_the_raters_columns() -> None:
    llm, transport = scripted_client(GOOD)
    rating, _ = asyncio.run(llm_judge.ajudge(ROW, llm, Counters()))
    assert rating.accuracy_0_2 == 2
    _, user = transport.calls[0]
    assert "rater note" not in user and "accuracy_0_2" not in user.split("<row>")[1]
    assert "Uttar Pradesh | 52579.0" in user


def test_a_claims_rating_on_a_decline_is_retried() -> None:
    decline = {**ROW, "outcome": "declined", "result_preview": ""}
    llm, transport = scripted_client(
        GOOD, {**GOOD, "claims_supported_0_1": None, "chart_appropriate_0_1": None}
    )
    rating, _ = asyncio.run(llm_judge.ajudge(decline, llm, Counters()))
    assert rating.claims_supported_0_1 is None and len(transport.calls) == 2


def _ratings(values: dict[str, list[int]]) -> dict[str, dict[str, str]]:
    n = len(next(iter(values.values())))
    return {f"R{i:03d}": {k: str(v[i]) for k, v in values.items()} for i in range(n)}


def test_adoption_needs_agreement_at_least_the_raters() -> None:
    sheet = {f"R{i:03d}": {"answer": "x" * (i + 1)} for i in range(6)}
    a = _ratings({"accuracy_0_2": [2, 2, 1, 0, 2, 1]})
    b = _ratings({"accuracy_0_2": [2, 1, 1, 0, 2, 1]})
    close = _ratings({"accuracy_0_2": [2, 2, 1, 0, 2, 1]})
    far = _ratings({"accuracy_0_2": [0, 0, 2, 2, 0, 0]})
    adopted = llm_judge.compare(close, a, b, sheet)["scales"]["accuracy_0_2"]
    assert adopted["judge_vs_A"]["exact_agreement"] == 1.0 and adopted["adopt"]
    assert not llm_judge.compare(far, a, b, sheet)["scales"]["accuracy_0_2"]["adopt"]


def test_empty_cells_are_left_out_and_lengths_are_split_in_halves() -> None:
    sheet = {f"R{i:03d}": {"answer": "x" * (i + 1)} for i in range(4)}
    a = _ratings({"accuracy_0_2": [2, 2, 1, 1], "claims_supported_0_1": [1, 1, 1, 1]})
    a["R003"]["claims_supported_0_1"] = ""
    judge = _ratings({"accuracy_0_2": [2, 2, 2, 2], "claims_supported_0_1": [1, 1, 1, 0]})
    report = llm_judge.compare(judge, a, a, sheet)
    assert report["scales"]["claims_supported_0_1"]["A_vs_B"]["rows"] == 3
    assert report["length_check"]["longer_half"] == {"judge": 2.0, "A": 1.0, "B": 1.0}


@pytest.mark.parametrize("value", [3, -1])
def test_out_of_scale_values_are_rejected(value: int) -> None:
    with pytest.raises(ValueError):
        llm_judge.JudgeRating(**{**GOOD, "accuracy_0_2": value})
