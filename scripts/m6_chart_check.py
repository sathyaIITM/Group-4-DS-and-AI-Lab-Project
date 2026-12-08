"""Chart appropriateness (objective O8) of released answers in saved runs, by rubric.

    python scripts/m6_chart_check.py --runs <run files> [--out outputs/reports/m6_test/<name>]

For every answered or charted case, the chart the agent chose (``chart_type``, recorded from
Milestone 6 on) is judged by ``analyst.evaluation.chart_check``, a rubric written separately
from the agent's chart rules. Records written before Milestone 6 hold no chart type; for them the
chart is recomputed from the result with the agent's rules and no plan, which treats every
question as a lookup (a ranking is then drawn unsorted), and the report says so.

Deterministic; no model call.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from analyst.contracts import QueryResult
from analyst.evaluation.chart_check import chart_appropriate
from analyst.tools.charts import select_chart


def _chart(case: dict[str, Any]) -> tuple[str, str, bool]:
    """(chart type, reason, recomputed) of one record."""
    if case.get("chart_type"):
        return str(case["chart_type"]), str(case.get("chart_reason") or ""), False
    rows = case.get("result_rows") or []
    result = QueryResult.model_validate(
        {
            "sql": case.get("sql") or "",
            "columns": [{"name": n, "type": "?"} for n in case.get("result_columns") or []],
            "rows": rows,
            "row_count": len(rows),
            "truncated": False,
            "dataset_versions": {},
            "exec_ms": 0,
        }
    )
    chart = select_chart(None, result)
    return chart.chart_type, chart.reason, True


def score_run(path: Path) -> dict[str, Any]:
    """Rubric verdict for every released answer of one run."""
    cases = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    released = [c for c in cases if c.get("outcome") in {"answered", "charted"}]
    verdicts = []
    recomputed = 0
    for case in released:
        chart_type, reason, again = _chart(case)
        recomputed += again
        ok, why = chart_appropriate(
            case.get("question") or "",
            chart_type,
            case.get("result_columns") or [],
            case.get("result_rows") or [],
            reason,
        )
        verdicts.append({"id": case.get("id"), "chart": chart_type, "appropriate": ok, "why": why})
    n = len(verdicts)
    return {
        "run": path.name,
        "released_answers": n,
        "charts_recomputed_without_plan": recomputed,
        "appropriate": sum(v["appropriate"] for v in verdicts),
        "share_appropriate": sum(v["appropriate"] for v in verdicts) / n if n else None,
        "inappropriate": [v for v in verdicts if not v["appropriate"]],
    }


def main() -> int:
    """Score the runs and write the JSON report."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", nargs="+", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    rows = [score_run(path) for path in args.runs]
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.with_suffix(".json").write_text(json.dumps(rows, indent=2) + "\n")
    for r in rows:
        print(
            f"{r['run']}: {r['appropriate']}/{r['released_answers']} appropriate "
            f"({r['charts_recomputed_without_plan']} recomputed without plan)"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
