"""Jev verifier procedure: the labelling sample spreads over items, and the cut-off keeps the
share of correct answers it promises."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "m6fb_jev_verifier.py"
spec = importlib.util.spec_from_file_location("m6fb_jev_verifier", SCRIPT)
verifier = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(verifier)


def test_every_item_comes_once_before_any_item_twice() -> None:
    cases = [{"id": f"e{i}", "n": k} for i in range(5) for k in range(3)]
    chosen = verifier.sample(cases, n=7, seed=1)
    ids = [c["id"] for c in chosen]
    assert len(set(ids[:5])) == 5 and len(chosen) == 7
    assert verifier.sample(cases, n=7, seed=1) == chosen  # reproducible


def test_the_cut_off_keeps_nine_in_ten_correct_answers() -> None:
    rng = np.random.default_rng(0)
    labels = np.array([1] * 80 + [0] * 20)
    scores = np.clip(labels * 0.3 + rng.uniform(0.3, 0.7, size=100), 0, 1)
    params = verifier.fit(scores, labels)
    keep = verifier.apply(params, scores) >= params["cutoff"]
    assert keep[labels == 1].mean() >= verifier.KEEP_CORRECT
    report = verifier.released_precision(labels, keep)
    assert report["precision_after"] >= report["precision_before"]


def test_the_sheet_hides_scores_and_gold() -> None:
    case = {
        "id": "e2e-501",
        "question": "Rainfall in Kerala?",
        "response": "Kerala had 3,000 mm.",
        "plan_places": "[{'name': 'Kerala', 'level': 'state'}]",
        "plan_periods": "[{'label': '2010'}]",
        "plan_indicators": "['rain']",
        "result_columns": "['geo_name', 'value']",
        "result_rows": "[['Kerala', 3000.0]]",
        "expected_values": "[3000.0]",
        "badge_probability": "0.9",
    }
    row = verifier.sheet_row("V001", case)
    assert row["plan"] == "places: Kerala; periods: 2010; indicators: rain"
    assert set(row) == set(verifier.SHEET_COLUMNS) and row["correct_0_1"] == ""
