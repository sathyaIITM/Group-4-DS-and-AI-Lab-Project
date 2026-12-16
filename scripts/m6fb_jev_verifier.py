"""A Jev verifier for plan errors, calibrated on hand-labelled development answers.

    python scripts/m6fb_jev_verifier.py sheet            # labelling sheet (no model call)
    set -a; source .env; set +a
    python scripts/m6fb_jev_verifier.py run              # Jev on the labelled and held-out answers
    python scripts/m6fb_jev_verifier.py evaluate         # fit on development, test on held-out

The rule checks of v5 (number trace, claim and intent check) catch answers that misstate the
result; they cannot see an answer that is faithful to a wrong plan (the wrong period, place or
measure). The zero-shot Jev verifier of Milestone 5 separated correct from wrong answers only
weakly (AUROC 0.547, final report Section 7.10). This procedure follows the plan of the backlog:

1. `sheet`: a sample of released answers from the development runs of v5 only
   (`outputs/predictions/m6_dev_v5_*.jsonl`; never test or held-out answers), spread over items
   before any item repeats, written to `data/labels/verifier_m6fb/label_sheet.csv` for hand
   labelling (`correct_0_1`: the answer is right for the question, including place, period and
   measure; `plan_error`: what is wrong, if anything). The key (sheet row to run and item) is
   written apart, `label_key.csv`, and is not shown to the labellers.
2. `run`: Jev answers two yes-or-no questions about each labelled answer and each released answer
   of the held-out runs (`m6f4_heldout_t3_v5_r*.jsonl`), given the question, the plan (places,
   periods, indicators), the SQL and the result: does the plan read the question correctly, and
   does the answer give what was asked. Writes `outputs/predictions/jev_verifier_m6fb.jsonl`.
3. `evaluate`: a logistic calibration of the Jev score and a cut-off are fitted on the labelled
   development answers only (the cut-off keeps at least 90 per cent of the correct answers); the
   result is measured on the held-out answers against the scorer v3 label. The verifier is
   adopted only if it raises the precision of released answers there and at least 40 held-out
   answers are wrong; otherwise the report says the evidence is insufficient.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PRED = ROOT / "outputs" / "predictions"
LABELS = ROOT / "data" / "labels" / "verifier_m6fb"
SCORES = PRED / "jev_verifier_m6fb.jsonl"
REPORT = ROOT / "outputs" / "reports" / "m6_feedback" / "jev_verifier"
DEV_RUNS = "m6_dev_v5_*.jsonl"
HELDOUT_RUNS = "m6f4_heldout_t3_v5_r*.jsonl"
HELDOUT_GOLD = [ROOT / "data" / "eval" / "e2e_heldout_m6_t3.v1.jsonl"]
SAMPLE, SEED, MAX_ROWS = 200, 0, 20
KEEP_CORRECT = 0.90  # the cut-off may withhold at most 10 per cent of correct answers
MIN_WRONG = 40
SHEET_COLUMNS = [
    "label_id",
    "earlier_turns",
    "question",
    "answer",
    "plan",
    "tables_used",
    "sql",
    "result_preview",
    "correct_0_1",
    "plan_error",
    "note",
]
QUESTIONS = {
    "plan_matches_question": (
        "Does the plan read the question correctly: the same places (and the right one where two "
        "places share a name), the same periods (the year convention the question uses) and the "
        "same measure? Answer no if any of them differs from what the question asks."
    ),
    "answer_gives_what_was_asked": (
        "Does the answer give what the question asks, for the places, periods and measure asked, "
        "and every value a comparison, ranking or series needs? Answer no if it answers a "
        "different question or leaves out part of what was asked."
    ),
}


def _field(value: Any) -> Any:
    """Run files store lists as their Python text; read them back."""
    import ast

    if isinstance(value, str) and value[:1] in "[{":
        try:
            return ast.literal_eval(value)
        except (ValueError, SyntaxError):
            return value
    return value


def released(pattern: str) -> list[dict[str, Any]]:
    """Released answers (answered or charted) of the run files, with the run name."""
    out = []
    for path in sorted(PRED.glob(pattern)):
        for line in path.read_text(encoding="utf-8").splitlines():
            case = json.loads(line)
            if case.get("outcome") in {"answered", "charted"}:
                out.append({**case, "run": path.name})
    return out


def plan_text(case: dict[str, Any]) -> str:
    """The plan in plain words: places, periods and indicators."""
    places = [p.get("name") for p in _field(case.get("plan_places")) or []]
    level = case.get("plan_all_places_level")
    periods = [p.get("label") for p in _field(case.get("plan_periods")) or []]
    indicators = _field(case.get("plan_indicators")) or []
    where = ", ".join(places) or (f"all {level}s" if level and level != "None" else "-")
    when = ", ".join(periods) or "-"
    return f"places: {where}; periods: {when}; indicators: {', '.join(indicators)}"


def sample(cases: list[dict[str, Any]], n: int = SAMPLE, seed: int = SEED) -> list[dict[str, Any]]:
    """Up to `n` answers, spread over items: every item once before any item twice."""
    by_item: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for case in cases:
        by_item[str(case["id"])].append(case)
    rng = random.Random(seed)  # noqa: S311 (a reproducible sample, not a secret)
    items = sorted(by_item)
    rng.shuffle(items)
    for item in items:
        rng.shuffle(by_item[item])
    chosen: list[dict[str, Any]] = []
    depth = 0
    while len(chosen) < n and any(len(v) > depth for v in by_item.values()):
        chosen += [by_item[i][depth] for i in items if len(by_item[i]) > depth][: n - len(chosen)]
        depth += 1
    return chosen


def sheet_row(label_id: str, case: dict[str, Any]) -> dict[str, str]:
    """One labelling row: what the agent saw and did, without any score or gold."""
    rows = _field(case.get("result_rows")) or []
    columns = _field(case.get("result_columns")) or []
    preview = "\n".join(
        [" | ".join(map(str, columns))] + [" | ".join(map(str, r)) for r in rows[:MAX_ROWS]]
    )
    prior = _field(case.get("prior_turns")) or []
    return {
        "label_id": label_id,
        "earlier_turns": " / ".join(map(str, prior)) if isinstance(prior, list) else "",
        "question": str(case.get("question") or ""),
        "answer": str(case.get("response") or ""),
        "plan": plan_text(case),
        "tables_used": ", ".join(_field(case.get("actual_dataset_ids")) or []),
        "sql": str(case.get("sql") or ""),
        "result_preview": preview,
        "correct_0_1": "",
        "plan_error": "",
        "note": "",
    }


def make_sheet() -> None:
    """Write the labelling sheet and its key from development answers only."""
    chosen = sample(released(DEV_RUNS))
    LABELS.mkdir(parents=True, exist_ok=True)
    with (LABELS / "label_sheet.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=SHEET_COLUMNS)
        writer.writeheader()
        for k, case in enumerate(chosen, 1):
            writer.writerow(sheet_row(f"V{k:03d}", case))
    with (LABELS / "label_key.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["label_id", "run", "id"])
        for k, case in enumerate(chosen, 1):
            writer.writerow([f"V{k:03d}", case["run"], case["id"]])
    items = len({c["id"] for c in chosen})
    print(f"{len(chosen)} answers from {items} development items -> {LABELS.relative_to(ROOT)}")


def state_text(row: dict[str, str]) -> str:
    """What Jev sees: the labelling row without the label columns."""
    keys = ["earlier_turns", "question", "plan", "tables_used", "sql", "answer", "result_preview"]
    return "\n".join(f"{k}: {row[k]}" for k in keys if row.get(k))


def run() -> None:
    """Ask Jev about every labelled development answer and every held-out answer."""
    from analyst.decisions.system_one import NoulQuestion, SystemOneClient

    with (LABELS / "label_sheet.csv").open(encoding="utf-8", newline="") as handle:
        dev = [("dev", r["label_id"], r) for r in csv.DictReader(handle)]
    held = [
        ("heldout", f"{c['run']}:{c['id']}", sheet_row(f"{c['run']}:{c['id']}", c))
        for c in released(HELDOUT_RUNS)
    ]
    questions = {k: NoulQuestion(instructions=v) for k, v in QUESTIONS.items()}
    client = SystemOneClient(
        "https://api.typesafe.ai", "jev-latest", os.environ["TYPESAFE_API_KEY"]
    )
    try:
        with SCORES.open("w", encoding="utf-8") as out:
            for split, key, row in [*dev, *held]:
                answer = client.ask(state_text(row), questions)
                record = {"split": split, "key": key, **answer.probabilities}
                out.write(json.dumps(record) + "\n")
    finally:
        client.close()
    print(f"{len(dev) + len(held)} answers scored -> {SCORES.relative_to(ROOT)}")


def score_of(record: dict[str, Any]) -> float:
    """The verifier score: both answers must be yes."""
    return float(record["plan_matches_question"]) * float(record["answer_gives_what_was_asked"])


def fit(scores: np.ndarray, labels: np.ndarray) -> dict[str, float]:
    """Logistic calibration of the score and the cut-off that keeps KEEP_CORRECT of correct."""
    from sklearn.linear_model import LogisticRegression

    model = LogisticRegression().fit(scores.reshape(-1, 1), labels.astype(int))
    calibrated = model.predict_proba(scores.reshape(-1, 1))[:, 1]
    correct = np.sort(calibrated[labels.astype(bool)])
    cutoff = (
        float(correct[int(np.floor((1 - KEEP_CORRECT) * len(correct)))]) if len(correct) else 0.5
    )
    return {
        "coef": float(model.coef_[0][0]),
        "intercept": float(model.intercept_[0]),
        "cutoff": cutoff,
    }


def apply(params: dict[str, float], scores: np.ndarray) -> np.ndarray:
    """Calibrated probability of a correct answer."""
    z = params["coef"] * scores + params["intercept"]
    return 1 / (1 + np.exp(-z))


def released_precision(labels: np.ndarray, keep: np.ndarray) -> dict[str, Any]:
    """Precision of released answers before and after the verifier, and what it withheld."""
    labels = labels.astype(bool)
    return {
        "answers": len(labels),
        "wrong": int((~labels).sum()),
        "precision_before": round(float(labels.mean()), 3) if len(labels) else None,
        "precision_after": round(float(labels[keep].mean()), 3) if keep.any() else None,
        "correct_withheld": int((labels & ~keep).sum()),
        "wrong_withheld": int((~labels & ~keep).sum()),
    }


def evaluate() -> dict[str, Any]:
    """Fit on labelled development answers; measure on the held-out answers."""
    from sklearn.metrics import roc_auc_score

    from analyst.evaluation import e2e_eval, scorer_v3

    records = [json.loads(x) for x in SCORES.read_text(encoding="utf-8").splitlines() if x]
    with (LABELS / "label_sheet_labelled.csv").open(encoding="utf-8", newline="") as handle:
        human = {r["label_id"]: r["correct_0_1"].strip() for r in csv.DictReader(handle)}
    dev = [
        (score_of(r), int(human[r["key"]]))
        for r in records
        if r["split"] == "dev" and human.get(r["key"])
    ]
    if not dev:
        raise SystemExit(
            "no labelled development answers: fill correct_0_1 in label_sheet_labelled.csv"
        )
    params = fit(np.array([s for s, _ in dev]), np.array([y for _, y in dev]))
    e2e_eval.SCORER_RULES = "v3"
    items = [i for g in HELDOUT_GOLD for i in e2e_eval.load_set(g)]
    truth = {}
    for path in sorted(PRED.glob(HELDOUT_RUNS)):
        run = [
            c
            for c in e2e_eval.read_predictions(path)
            if c.get("outcome") in {"answered", "charted"}
        ]
        for case in e2e_eval.apply_gold(run, items):
            truth[f"{path.name}:{case['id']}"] = bool(scorer_v3.success(e2e_eval.v3_checks(case)))
    held = [
        (score_of(r), truth[r["key"]])
        for r in records
        if r["split"] == "heldout" and r["key"] in truth
    ]
    s, y = np.array([a for a, _ in held]), np.array([b for _, b in held])
    keep = apply(params, s) >= params["cutoff"]
    result = released_precision(y, keep)
    auroc = float(roc_auc_score(y, s)) if 0 < y.sum() < len(y) else None
    gain = (result["precision_after"] or 0) - (result["precision_before"] or 0)
    report = {
        "fitted_on": {"development_answers": len(dev), "correct": sum(y for _, y in dev)},
        "calibration": params,
        "heldout": {**result, "auroc": round(auroc, 3) if auroc is not None else None},
        "adopt": bool(gain > 0 and result["wrong"] >= MIN_WRONG),
        "rule": (
            f"adopt if held-out precision rises and at least {MIN_WRONG} held-out answers are wrong"
        ),
    }
    if result["wrong"] < MIN_WRONG:
        report["note"] = (
            f"insufficient evidence: {result['wrong']} wrong held-out answers (need {MIN_WRONG}); "
            "a larger set written blind to the agent is needed"
        )
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return report


def main() -> int:
    """Run one step."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", choices=["sheet", "run", "evaluate"])
    step = parser.parse_args().step
    {"sheet": make_sheet, "run": run, "evaluate": evaluate}[step]()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
