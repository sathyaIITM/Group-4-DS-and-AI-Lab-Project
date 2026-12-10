"""Provenance demonstration (Milestone 6, item P9) from saved run records; no model call.

Reads the run records of the demonstration questions (``data/eval/provenance_demo.v1.jsonl``,
run with ``python -m analyst.evaluation.e2e_eval run ... --set data/eval/provenance_demo.v1.jsonl``),
writes each record's provenance report as Markdown, and summarises per category and overall:
the action taken against the expected action, the share of the answers' numbers traced to a
result cell or a derived value (P7), whether each expected quality flag appears in the report
(P5), and whether each expected gap is named.

Usage:
    python scripts/m6_provenance_demo.py \
        --predictions outputs/predictions/m6_provenance_demo_v5.jsonl \
        --out outputs/reports/m6_provenance
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from analyst.evidence.provenance import ProvenanceReport, render_markdown

SET = Path("data/eval/provenance_demo.v1.jsonl")
ANSWERED = {"answered", "charted"}
ACTIONS = {
    "answered": "answer",
    "charted": "answer",
    "clarifying": "clarify",
    "declined": "decline",
    "abstained": "abstain",
}


def _jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _gap_named(gap: Any, report: dict[str, Any] | None, response: str) -> bool | None:
    """Whether an expected gap (period or place absent) appears in the report or the answer."""
    if not gap:
        return None
    wanted = [str(g) for g in (gap if isinstance(gap, list) else [gap])]
    summary = ((report or {}).get("quality") or {}).get("summary") or {}
    named = " ".join(
        [*summary.get("missing_periods", []), *summary.get("missing_places", [])]
        + summary.get("missing_months", [])
        + [response]
    ).casefold()
    return all(w.casefold() in named for w in wanted)


def item_row(item: dict[str, Any], record: dict[str, Any] | None) -> dict[str, Any]:
    """One demonstration question: action, numbers traced, flags and gaps found."""
    if record is None:
        return {"id": item["id"], "category": item["category"], "run": False}
    report = record.get("provenance")
    outcome = str(record.get("outcome"))
    numbers = (report or {}).get("numbers") or {}
    summary = ((report or {}).get("quality") or {}).get("summary") or {}
    expected_flags = {k: v for k, v in (item.get("expected_flags") or {}).items() if k != "reported"}
    found_flags = summary.get("flag_counts", {})
    return {
        "id": item["id"],
        "category": item["category"],
        "run": True,
        "expected_action": item["expected_action"],
        "action": ACTIONS.get(outcome, outcome),
        "action_ok": ACTIONS.get(outcome, outcome) == item["expected_action"],
        "report": report is not None,
        "report_expected": outcome in ANSWERED,
        "numbers_traced": numbers.get("traced", 0),
        "numbers_untraced": numbers.get("untraced", 0),
        "flags_expected": expected_flags,
        "flags_found": {k: found_flags.get(k, 0) for k in expected_flags},
        "flags_ok": all(found_flags.get(k, 0) >= 1 for k in expected_flags) if expected_flags else None,
        "gap_named": _gap_named(item.get("expected_gap"), report, str(record.get("response", ""))),
        "comparison_rows": ((report or {}).get("comparison") or {}).get("row_count"),
        "gaps": (report or {}).get("gaps", []),
    }


def summarise(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Per category and overall totals of the item rows."""
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[row["category"]].append(row)
        groups["overall"].append(row)

    def totals(items: list[dict[str, Any]]) -> dict[str, Any]:
        run = [r for r in items if r["run"]]
        traced = sum(r["numbers_traced"] for r in run)
        untraced = sum(r["numbers_untraced"] for r in run)
        flags = [r["flags_ok"] for r in run if r["flags_ok"] is not None]
        gaps = [r["gap_named"] for r in run if r["gap_named"] is not None]
        return {
            "items": len(items),
            "run": len(run),
            "action_ok": sum(r["action_ok"] for r in run),
            "reports": sum(r["report"] for r in run),
            "reports_expected": sum(r["report_expected"] for r in run),
            "numbers_traced": traced,
            "numbers_total": traced + untraced,
            "share_traced": round(traced / (traced + untraced), 3) if traced + untraced else None,
            "flags_ok": f"{sum(flags)}/{len(flags)}",
            "gaps_named": f"{sum(gaps)}/{len(gaps)}",
        }

    return {name: totals(items) for name, items in groups.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--set", type=Path, default=SET)
    parser.add_argument("--out", type=Path, default=Path("outputs/reports/m6_provenance"))
    args = parser.parse_args()
    items = _jsonl(args.set)
    records = {r["id"]: r for r in _jsonl(args.predictions)}
    args.out.mkdir(parents=True, exist_ok=True)
    rows = []
    for item in items:
        record = records.get(item["id"])
        rows.append(item_row(item, record))
        if record and record.get("provenance"):
            report = ProvenanceReport.model_validate(record["provenance"])
            (args.out / f"{item['id']}.md").write_text(render_markdown(report), encoding="utf-8")
    result = {"predictions": str(args.predictions), "items": rows, "summary": summarise(rows)}
    (args.out / "summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    for name, totals in result["summary"].items():
        print(name, json.dumps(totals))


if __name__ == "__main__":
    main()
