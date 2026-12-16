"""Which recorded charts change under the current chart rules, and does the rubric accept them.

    python scripts/m6fb_chart_rule_impact.py [--runs 'outputs/predictions/m6f4_*.jsonl']

Every record of the final runs holds the chart type the agent chose (`chart_type`), the plan
operation and the result rows. This script recomputes the chart with the current
`analyst.tools.charts.select_chart` from the same rows and operation and lists every record whose
chart type changes, with the verdict of the independent chart rubric
(`analyst.evaluation.chart_check`, objective O8) on the new chart. On the code of `m6-freeze-4`
the recomputation gives the recorded type for every record, so each change listed comes from a
later change to the chart rules. Deterministic; no model call. Writes
`outputs/reports/m6_feedback/chart_rule_impact.{json,md}`.
"""

from __future__ import annotations

import argparse
import ast
import json
from collections import Counter
from pathlib import Path
from typing import Any

from analyst.agents.stubs import stub_plan
from analyst.contracts import IndicatorRef, QueryResult
from analyst.evaluation.chart_check import chart_appropriate
from analyst.tools.charts import select_chart

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "reports" / "m6_feedback" / "chart_rule_impact"


def _field(value: Any) -> Any:
    """Run files store lists as their Python text; read them back."""
    if isinstance(value, str):
        try:
            return ast.literal_eval(value)
        except (ValueError, SyntaxError):
            return value
    return value


def recompute(case: dict[str, Any]) -> tuple[str, str] | None:
    """(chart type, reason) the current rules give a record, or None without a chart decision."""
    rows, columns = _field(case.get("result_rows")), _field(case.get("result_columns"))
    if not case.get("chart_type") or not isinstance(rows, list) or not rows:
        return None
    result = QueryResult.model_validate(
        {
            "sql": "",
            "columns": [{"name": n, "type": "?"} for n in columns],
            "rows": rows,
            "row_count": len(rows),
            "truncated": False,
            "dataset_versions": {},
            "exec_ms": 0,
        }
    )
    unit = case.get("unit") or ""
    indicators = _field(case.get("plan_indicators")) or ["x"]
    plan = stub_plan("x").model_copy(
        update={
            "operation": _field(case.get("plan_operation")) or "lookup",
            "indicators": [IndicatorRef(indicator_id=i, label=i, unit=unit) for i in indicators],
        }
    )
    spec = select_chart(plan, result)
    return spec.chart_type, spec.reason


def main() -> int:
    """Recompute every recorded chart and write the changes."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", default="outputs/predictions/m6f4_*.jsonl")
    args = parser.parse_args()
    files = sorted(ROOT.glob(args.runs))
    total, changes = 0, []
    for path in files:
        for line in path.read_text(encoding="utf-8").splitlines():
            case = json.loads(line)
            new = recompute(case)
            if new is None:
                continue
            total += 1
            if new[0] != case["chart_type"]:
                columns, rows = _field(case["result_columns"]), _field(case["result_rows"])
                ok, why = chart_appropriate(case["question"], new[0], columns, rows, new[1])
                changes.append(
                    {
                        "run": path.name,
                        "id": case["id"],
                        "question": case["question"],
                        "operation": case.get("plan_operation"),
                        "recorded": case["chart_type"],
                        "now": new[0],
                        "reason": new[1],
                        "rubric_accepts": ok,
                        "rubric_detail": why,
                    }
                )
    report = {
        "runs": [p.name for p in files],
        "records_with_a_chart_decision": total,
        "changed": len(changes),
        "questions_changed": len({c["id"] for c in changes}),
        "transitions": dict(Counter(f"{c['recorded']} -> {c['now']}" for c in changes)),
        "rubric_accepts_all_changes": all(c["rubric_accepts"] for c in changes),
        "changes": changes,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    lines = [
        f"Chart rules now against the charts recorded in {len(files)} run files: "
        f"{total} records with a chart decision, {len(changes)} change "
        f"({report['questions_changed']} questions); rubric accepts every change: "
        f"{report['rubric_accepts_all_changes']}.",
        "",
        "| Run | Item | Operation | Recorded | Now | Rubric |",
        "| --- | --- | --- | --- | --- | --- |",
        *(
            f"| {c['run']} | {c['id']} | {c['operation']} | {c['recorded']} | {c['now']} | "
            f"{'accepts' if c['rubric_accepts'] else 'rejects'} |"
            for c in changes
        ),
    ]
    OUT.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
