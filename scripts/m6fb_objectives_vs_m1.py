"""Objectives measured as Milestone 1 defined them, from committed runs (no model call).

    python scripts/m6fb_objectives_vs_m1.py [--out outputs/reports/m6_feedback/objectives_vs_m1]

The final report (Section 7.5) gave some objectives in a different form from the Milestone 1 plan
(Milestone1_Report.md, Section 9.1). This script measures them in the planned form:

- O1, O6, O7: one version ladder v0 to v5 on the items every version was run on, the 60 items of
  `e2e_test.v1` (v0 to v2 were run only on these in Milestone 4). Scorer v2 is used for every
  version, because the records of v0 to v2 were written before Milestone 5 and hold no plan or
  evidence fields, which scorer v3 needs. Per run: success, execution accuracy (EX), abstention
  precision, model calls and cost per answered question, latency p95; mean and range over runs.
- O1: the paired difference in EX between v5 and v0 (and v2, the first version whose EX met the
  provisional target in Milestone 4), with a bootstrap 95 per cent interval over the answer items.
- O3: a bootstrap 95 per cent interval for the expected calibration error of the confidence badge,
  resampling items (all runs of an item together), on the test and held-out runs of the final
  version with the frozen badge table.

Deterministic (fixed seed). Writes `<out>.json` and `<out>.md`.
"""

from __future__ import annotations

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

from analyst.evaluation import e2e_eval
from analyst.evaluation.metrics import execution_accuracy
from analyst.evaluation.verification_records import badge_of
from analyst.tools.confidence import expected_calibration_error

ROOT = Path(__file__).resolve().parents[1]
PRED = ROOT / "outputs" / "predictions"
COMMON = ROOT / "data" / "eval" / "e2e_test.v1.jsonl"
TEST = [
    ROOT / "data" / "eval" / "e2e_test.v1.jsonl",
    ROOT / "data" / "eval" / "e2e_test_ext.v1.jsonl",
    ROOT / "data" / "eval" / "e2e_test_t1.v1.jsonl",
]
HELDOUT = [ROOT / "data" / "eval" / "e2e_heldout_m6_t3.v1.jsonl"]
LADDER = {
    "v0": ("final_test_v0_r*.jsonl", "Milestone 4, fixed workflow, generic prompts"),
    "v1": ("final_test_v1_r*.jsonl", "Milestone 4, domain knowledge and retrieval"),
    "v2": ("final_test_v2_r*.jsonl", "Milestone 4, verified examples, Jev routing"),
    "v3": ("m6_test140_v3_r*.jsonl", "Milestone 5 commit, GEPA intent prompt"),
    "v4": ("m6_test140_v4_r*.jsonl", "Milestone 5 commit, Kev on the domain decision"),
    "v5": ("m6f4_test_v5_r*.jsonl", "m6-freeze-4, checks, badge, provenance, O4 fixes"),
}
METRICS = [
    ("Success (scorer v2)", "success_rate", "{:.3f}"),
    ("Execution accuracy (EX)", "execution_accuracy", "{:.3f}"),
    ("Abstention precision", "abstention_precision", "{:.3f}"),
    ("Model calls per answered question", "calls_per_answered", "{:.2f}"),
    ("Cost per answered question (USD, est.)", "cost_per_answered_usd_est", "{:.4f}"),
    ("Latency p95 (s)", "latency_ms.p95", "{:.1f}"),
]
SEED, RESAMPLES = 0, 10_000


def _runs(pattern: str) -> list[Path]:
    return sorted(PRED.glob(pattern))


def _common_runs(pattern: str, ids: set[str], gold: list[dict[str, Any]]) -> list[list[dict]]:
    """Each run of a version restricted to the common items, with the current gold applied."""
    runs = []
    for path in _runs(pattern):
        cases = [c for c in e2e_eval.read_predictions(path) if str(c["id"]) in ids]
        if {str(c["id"]) for c in cases} != ids:
            raise ValueError(f"{path.name} does not hold every common item")
        runs.append(e2e_eval.apply_gold(cases, gold))
    return runs


def _value(report: dict[str, Any], key: str) -> float | None:
    node: Any = report
    for part in key.split("."):
        node = node.get(part) if isinstance(node, dict) else None
    if node is None:
        return None
    return float(node) / 1000 if key.startswith("latency_ms") else float(node)


def _ex_per_item(runs: list[list[dict]]) -> dict[str, float]:
    """Per answer item, the share of runs whose executed query returned the reference result."""
    hits: dict[str, list[float]] = defaultdict(list)
    for cases in runs:
        for case in cases:
            if case.get("expected_action") != "answer":
                continue
            if case.get("sql") and case.get("gold_rows") is not None and case.get("gold_sql"):
                triple = (case["gold_sql"], case.get("result_rows", []), case["gold_rows"])
                hits[str(case["id"])].append(execution_accuracy([triple], projected=True))
            else:
                hits[str(case["id"])].append(0.0)
    return {k: float(np.mean(v)) for k, v in hits.items()}


def _paired(a: dict[str, float], b: dict[str, float]) -> dict[str, Any]:
    ids = sorted(a)
    diff = np.array([b[i] - a[i] for i in ids])
    rng = np.random.default_rng(SEED)
    means = diff[rng.integers(0, len(ids), size=(RESAMPLES, len(ids)))].mean(axis=1)
    return {
        "answer_items": len(ids),
        "a_ex": float(np.mean([a[i] for i in ids])),
        "b_ex": float(np.mean([b[i] for i in ids])),
        "difference_b_minus_a": float(diff.mean()),
        "difference_ci95": [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))],
    }


def ladder() -> dict[str, Any]:
    """Score every version on the common items and compare execution accuracy in pairs."""
    gold = e2e_eval.load_set(COMMON)
    ids = {str(i["id"]) for i in gold}
    e2e_eval.SCORER_RULES = "v2"
    rows: dict[str, Any] = {}
    per_item: dict[str, dict[str, float]] = {}
    for version, (pattern, what) in LADDER.items():
        runs = _common_runs(pattern, ids, gold)
        reports = [e2e_eval.score_cases(cases) for cases in runs]
        metrics = {}
        for _, key, _ in METRICS:
            values = [v for r in reports if (v := _value(r, key)) is not None]
            metrics[key] = {
                "mean": statistics.fmean(values) if values else None,
                "min": min(values) if values else None,
                "max": max(values) if values else None,
            }
        rows[version] = {
            "what": what,
            "runs": [p.name for p in _runs(pattern)],
            "metrics": metrics,
        }
        per_item[version] = _ex_per_item(runs)
    return {
        "items": len(ids),
        "gold": str(COMMON.relative_to(ROOT)),
        "scorer_rules": "v2",
        "versions": rows,
        "ex_paired": {
            "v5_vs_v0": _paired(per_item["v0"], per_item["v5"]),
            "v5_vs_v2": _paired(per_item["v2"], per_item["v5"]),
            "v2_vs_v0": _paired(per_item["v0"], per_item["v2"]),
        },
    }


def badge_ece(pattern: str, gold_files: list[Path]) -> dict[str, Any]:
    """ECE of the frozen badge table with an item-level bootstrap 95 per cent interval."""
    table = json.loads((ROOT / "configs" / "confidence_badge.json").read_text())["probability"]
    catalogue_path = ROOT / "data" / "processed" / "catalogue.json"
    catalogue = {t["dataset_id"]: t for t in json.loads(catalogue_path.read_text())["tables"]}
    items = [i for g in gold_files for i in e2e_eval.load_set(g)]
    follow = {str(i["id"]): bool(i.get("prior_turns")) for i in items}
    e2e_eval.SCORER_RULES = "v3"
    by_item: dict[str, list[tuple[float, bool]]] = defaultdict(list)
    for path in _runs(pattern):
        run = [c for c in e2e_eval.read_predictions(path) if str(c["id"]) in follow]
        for case in e2e_eval.apply_gold(run, items):
            if case.get("outcome") not in {"answered", "charted"}:
                continue
            badge = badge_of(case, catalogue, follow[str(case["id"])])
            by_item[str(case["id"])].append(
                (float(table[badge]), bool(e2e_eval._case_success(case)))
            )
    ids = sorted(by_item)
    pairs = [p for i in ids for p in by_item[i]]
    ece = expected_calibration_error([p for p, _ in pairs], [o for _, o in pairs])
    rng = np.random.default_rng(SEED)
    samples = []
    for _ in range(2_000):  # ECE is not a mean of items: 2,000 resamples of whole items
        chosen = rng.integers(0, len(ids), size=len(ids))
        draw = [p for k in chosen for p in by_item[ids[k]]]
        samples.append(expected_calibration_error([p for p, _ in draw], [o for _, o in draw]))
    return {
        "runs": [p.name for p in _runs(pattern)],
        "released_answers": len(pairs),
        "items": len(ids),
        "ece": ece,
        "ece_ci95": [float(np.percentile(samples, 2.5)), float(np.percentile(samples, 97.5))],
        "resamples": 2_000,
    }


def markdown(report: dict[str, Any]) -> str:
    """Render the ladder, the paired EX differences and the badge ECE as Markdown tables."""
    lad = report["ladder"]
    versions = list(lad["versions"])
    lines = [
        f"Version ladder on the {lad['items']} items every version was run on "
        f"(`{lad['gold']}`), scorer {lad['scorer_rules']}: mean over runs (minimum to maximum).",
        "",
        "| Measure | " + " | ".join(versions) + " |",
        "| --- | " + " | ".join("---" for _ in versions) + " |",
    ]
    for label, key, fmt in METRICS:
        cells = []
        for v in versions:
            m = lad["versions"][v]["metrics"][key]
            if m["mean"] is None:
                cells.append("-")
            elif m["min"] == m["max"]:
                cells.append(fmt.format(m["mean"]))
            else:
                cells.append(
                    f"{fmt.format(m['mean'])} ({fmt.format(m['min'])}-{fmt.format(m['max'])})"
                )
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    lines.append(
        "| Runs | " + " | ".join(str(len(lad["versions"][v]["runs"])) for v in versions) + " |"
    )
    lines += [
        "",
        "Paired difference in execution accuracy (answer items; bootstrap 95% interval):",
        "",
    ]
    lines += ["| Comparison | Answer items | EX (a) | EX (b) | Difference | 95% interval |"]
    lines += ["| --- | --- | --- | --- | --- | --- |"]
    for name, p in lad["ex_paired"].items():
        lo, hi = p["difference_ci95"]
        lines.append(
            f"| {name.replace('_vs_', ' against ')} | {p['answer_items']} | {p['a_ex']:.3f} | "
            f"{p['b_ex']:.3f} | {p['difference_b_minus_a']:+.3f} | {lo:+.3f} to {hi:+.3f} |"
        )
    lines += [
        "",
        "Confidence badge, frozen table (v5, `m6-freeze-4`): ECE with an item bootstrap.",
        "",
    ]
    lines += [
        "| Set | Released answers | Items | ECE | 95% interval |",
        "| --- | --- | --- | --- | --- |",
    ]
    for name, b in report["badge"].items():
        lo, hi = b["ece_ci95"]
        lines.append(
            f"| {name} | {b['released_answers']} | {b['items']} | {b['ece']:.3f} | "
            f"{lo:.3f} to {hi:.3f} |"
        )
    return "\n".join(lines) + "\n"


def main() -> int:
    """Write the report."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--out", type=Path, default=ROOT / "outputs/reports/m6_feedback/objectives_vs_m1"
    )
    args = parser.parse_args()
    report = {
        "ladder": ladder(),
        "badge": {
            "test (140 items, 3 runs)": badge_ece("m6f4_test_v5_r*.jsonl", TEST),
            "held-out (39 items, 3 runs)": badge_ece("m6f4_heldout_t3_v5_r*.jsonl", HELDOUT),
        },
        "seed": SEED,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    args.out.with_suffix(".md").write_text(markdown(report))
    print(markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
