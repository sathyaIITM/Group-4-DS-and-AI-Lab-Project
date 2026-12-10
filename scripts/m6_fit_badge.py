"""Fit and evaluate the confidence badge's probabilities (Milestone 6, R6; objective O3).

    python scripts/m6_fit_badge.py fit --runs outputs/predictions/m5_dev_v2_r1.jsonl \
        --gold data/eval/e2e_dev.v1.jsonl data/eval/e2e_dev_extra.v1.jsonl \
               data/eval/e2e_dev_m5.v1.jsonl
    python scripts/m6_fit_badge.py evaluate --runs <test runs> --gold <test sets> \
        [--out outputs/reports/m6_test/<name>]

``fit`` badges every released answer of the development runs with the v5 rules
(``analyst.tools.confidence``), scores it with scorer v3 against the validated gold, and writes
the success rate of each badge to ``configs/confidence_badge.json``, shrunk towards the overall
success rate with the weight of two answers: (successes + 2 x overall) / (answers + 2). Add-one
smoothing would pull a small, fully correct badge below a larger one. Only development items
are used.

``evaluate`` badges the released answers of other runs (the recorded badge for v5 runs), and
reports per badge the answers, successes and success rate, the expected calibration error of the
badge probability (one bin per badge) and the Brier score. Deterministic; no model call.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

from analyst.evaluation import e2e_eval
from analyst.evaluation.verification_records import badge_of
from analyst.tools.confidence import BADGE_TABLE, BADGES, expected_calibration_error

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = ROOT / "data" / "processed" / "catalogue.json"


def _released(runs: list[Path], gold: list[Path]) -> list[tuple[dict[str, Any], bool]]:
    """Released answers with the follow-up flag of their item (the item has earlier turns)."""
    items = [i for g in gold for i in e2e_eval.load_set(g)]
    follow = {str(i["id"]): bool(i.get("prior_turns")) for i in items}
    cases = []
    for path in runs:
        run = [c for c in e2e_eval.read_predictions(path) if str(c["id"]) in follow]
        cases += e2e_eval.apply_gold(run, items)
    return [(c, follow[str(c["id"])]) for c in cases if c.get("outcome") in {"answered", "charted"}]


def badged(runs: list[Path], gold: list[Path]) -> list[tuple[str, bool]]:
    """(badge, success) of every released answer in the runs."""
    catalogue = {t["dataset_id"]: t for t in json.loads(CATALOGUE.read_text())["tables"]}
    return [
        (badge_of(case, catalogue, follow_up), e2e_eval._case_success(case))
        for case, follow_up in _released(runs, gold)
    ]


def fit(runs: list[Path], gold: list[Path]) -> dict[str, Any]:
    """Smoothed success rate of each badge on development runs."""
    pairs = badged(runs, gold)
    answers, successes = Counter(b for b, _ in pairs), Counter(b for b, ok in pairs if ok)
    overall = sum(ok for _, ok in pairs) / len(pairs) if pairs else 0.5
    return {
        "fitted_on": [str(p.relative_to(ROOT)) if p.is_absolute() else str(p) for p in runs],
        "gold": [str(g) for g in gold],
        "fitted": date.today().isoformat(),
        "smoothing": "(successes + 2 x overall) / (answers + 2)",
        "overall_success": round(overall, 4),
        "answers": {b: answers[b] for b in BADGES},
        "successes": {b: successes[b] for b in BADGES},
        "probability": {
            b: round((successes[b] + 2 * overall) / (answers[b] + 2), 4) for b in BADGES
        },
    }


def evaluate(runs: list[Path], gold: list[Path], table: dict[str, Any]) -> dict[str, Any]:
    """Success per badge, ECE and Brier score of the badge probability on other runs."""
    pairs = badged(runs, gold)
    probability = table["probability"]
    probs = [float(probability[b]) for b, _ in pairs]
    outcomes = [ok for _, ok in pairs]
    per_badge = {}
    for b in BADGES:
        hits = [ok for badge, ok in pairs if badge == b]
        per_badge[b] = {
            "answers": len(hits),
            "successes": sum(hits),
            "success_rate": sum(hits) / len(hits) if hits else None,
            "probability": probability[b],
        }
    return {
        "runs": [str(p) for p in runs],
        "released_answers": len(pairs),
        "per_badge": per_badge,
        "ece": expected_calibration_error(probs, outcomes) if pairs else None,
        "brier": sum((p - o) ** 2 for p, o in zip(probs, outcomes, strict=True)) / len(pairs)
        if pairs
        else None,
    }


def main() -> int:
    """Fit the badge table on development runs, or evaluate it on other runs."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=["fit", "evaluate"])
    parser.add_argument("--runs", nargs="+", type=Path, required=True)
    parser.add_argument("--gold", nargs="+", type=Path, required=True)
    parser.add_argument("--table", type=Path, default=ROOT / BADGE_TABLE)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    e2e_eval.SCORER_RULES = "v3"
    if args.action == "fit":
        result = fit(args.runs, args.gold)
        args.table.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    else:
        result = evaluate(args.runs, args.gold, json.loads(args.table.read_text()))
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.with_suffix(".json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
