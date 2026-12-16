"""Regression check of the changes made after the code freeze, against the frozen final runs.

    python scripts/m6fb_regression.py

One live run of v5 on the branch `feature/m6-feedback-backlog` (chart rule, router context on
follow-ups, the closest-table offer on declines, five-turn history) on the 140 test items
(`m6fb_test_v5_r1`) and the 39 held-out items (`m6fb_heldout_t3_v5_r1`) is scored with scorer v3
and set against the three frozen runs of `m6-freeze-4` (`m6f4_*_v5_r1..r3`). Besides the overall
success and abstention precision, it reports the items the changes touch: follow-ups (items with
earlier turns), expected declines, and answers with a chart. One new run cannot show a
significant difference; it shows whether the new run falls inside the range of the frozen runs.
No model call. Writes `outputs/reports/m6_feedback/regression.{json,md}`.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from analyst.evaluation import e2e_eval

ROOT = Path(__file__).resolve().parents[1]
PRED = ROOT / "outputs" / "predictions"
OUT = ROOT / "outputs" / "reports" / "m6_feedback" / "regression"
SETS = {
    "test (140)": (
        [
            ROOT / "data" / "eval" / f
            for f in ("e2e_test.v1.jsonl", "e2e_test_ext.v1.jsonl", "e2e_test_t1.v1.jsonl")
        ],
        "m6f4_test_v5_r*.jsonl",
        "m6fb_test_v5_r*.jsonl",
    ),
    "held-out (39)": (
        [ROOT / "data" / "eval" / "e2e_heldout_m6_t3.v1.jsonl"],
        "m6f4_heldout_t3_v5_r*.jsonl",
        "m6fb_heldout_t3_v5_r*.jsonl",
    ),
}


def _summary(cases: list[dict[str, Any]], follow: set[str]) -> dict[str, Any]:
    report = e2e_eval.score_cases(cases)
    ok = {str(c["id"]): bool(e2e_eval._case_success(c)) for c in cases}
    subsets = {
        "follow_up": [i for i in ok if i in follow],
        "expected_decline": [str(c["id"]) for c in cases if c.get("expected_action") == "decline"],
        "charted_or_answered_with_chart": [
            str(c["id"])
            for c in cases
            if c.get("chart_type") not in (None, "", "None", "table_only", "single_value")
        ],
    }
    return {
        "items": len(cases),
        "success": round(report["success_rate"], 3),
        "abstention_precision": report["abstention_precision"],
        "outcomes": dict(Counter(str(c.get("outcome")) for c in cases)),
        "error_categories": report.get("error_categories"),
        "subsets": {
            name: {"items": len(ids), "success": sum(ok[i] for i in ids)}
            for name, ids in subsets.items()
        },
        "offers": sum(
            1
            for c in cases
            if c.get("outcome") == "declined"
            and c.get("clarify_options_asked") not in (None, "[]", [])
        ),
    }


def main() -> int:
    """Score the new and the frozen runs and write the comparison."""
    e2e_eval.SCORER_RULES = "v3"
    report: dict[str, Any] = {}
    for name, (gold_files, frozen, new) in SETS.items():
        items = [i for g in gold_files for i in e2e_eval.load_set(g)]
        follow = {str(i["id"]) for i in items if i.get("prior_turns")}
        rows = {}
        for label, pattern in (("frozen", frozen), ("new", new)):
            rows[label] = [
                {
                    "run": p.name,
                    **_summary(e2e_eval.apply_gold(e2e_eval.read_predictions(p), items), follow),
                }
                for p in sorted(PRED.glob(pattern))
            ]
        report[name] = rows
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    lines = [
        "Regression check: v5 after the post-freeze changes against the frozen `m6-freeze-4` runs "
        "(scorer v3).",
        "",
        "| Set | Run | Success | Abstention precision | Follow-ups right | Expected declines right "
        "| Answers with a chart right | Declines with an offer |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for name, rows in report.items():
        for label in ("frozen", "new"):
            for r in rows[label]:
                s = r["subsets"]
                ap = r["abstention_precision"]
                cells = [
                    name,
                    f"{r['run']} ({label})",
                    f"{r['success']:.3f}",
                    f"{ap:.3f}" if ap is not None else "-",
                    f"{s['follow_up']['success']}/{s['follow_up']['items']}",
                    f"{s['expected_decline']['success']}/{s['expected_decline']['items']}",
                    f"{s['charted_or_answered_with_chart']['success']}/"
                    f"{s['charted_or_answered_with_chart']['items']}",
                    str(r["offers"]),
                ]
                lines.append("| " + " | ".join(cells) + " |")
    OUT.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
