"""LLM judge on the 50 rated answers of Milestone 6, scored against the two human raters.

    set -a; source .env; set +a
    python scripts/m6fb_llm_judge.py run      # one hosted-model call per row (large tier)
    python scripts/m6fb_llm_judge.py score    # no model call

`run` rates every row of `data/labels/rating_m6/rating_sheet_A.csv` (the sheet as the raters
received it; the two sheets hold the same answers in the same order) with the judge prompt
(`configs/prompts/judge.v1.md`) on the large tier of `configs/model.yaml`, a different model from
the one that wrote the answers (the small tier), to limit self-preference. It writes
`outputs/predictions/llm_judge_rating_m6.jsonl`. Cost: 50 calls of about 2,500 input and 300
output tokens, about USD 0.15 at the prices in `configs/model.yaml`.

`score` compares the judge with raters A and B (`rating_sheet_{A,B}_rated.csv`) on every scale
(`analyst.evaluation.llm_judge.compare`) and writes
`outputs/reports/m6_feedback/llm_judge.{json,md}`.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
from pathlib import Path
from typing import Any

from analyst.evaluation import llm_judge

ROOT = Path(__file__).resolve().parents[1]
SHEETS = ROOT / "data" / "labels" / "rating_m6"
PRED = ROOT / "outputs" / "predictions" / "llm_judge_rating_m6.jsonl"
OUT = ROOT / "outputs" / "reports" / "m6_feedback" / "llm_judge"


def _read(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return {row["rating_id"]: row for row in csv.DictReader(handle)}


class _Counter:
    llm_calls = 0


async def _run(tier: str) -> None:
    from analyst.inference.llm import LlmClient

    sheet = _read(SHEETS / "rating_sheet_A.csv")
    llm = LlmClient.from_config(tier=tier, max_llm_calls=10_000)
    counters = _Counter()
    PRED.parent.mkdir(parents=True, exist_ok=True)
    cost = 0.0
    with PRED.open("w", encoding="utf-8") as out:
        for rating_id, row in sheet.items():
            rating, record = await llm_judge.ajudge(row, llm, counters)
            cost += float(getattr(record, "cost_usd_est", 0.0) or 0.0)
            entry: dict[str, Any] = {
                "rating_id": rating_id,
                **rating.model_dump(),
                "model": getattr(record, "model", None),
                "prompt_id": "judge.v1",
                "cost_usd_est": getattr(record, "cost_usd_est", None),
            }
            out.write(json.dumps(entry) + "\n")
    print(f"{len(sheet)} rows judged, {counters.llm_calls} calls, USD {cost:.4f} (est.)")


def _score() -> dict[str, Any]:
    judge = llm_judge.read_judged(PRED.read_text(encoding="utf-8").splitlines())
    sheet = _read(SHEETS / "rating_sheet_A.csv")
    rater_a = _read(SHEETS / "rating_sheet_A_rated.csv")
    rater_b = _read(SHEETS / "rating_sheet_B_rated.csv")
    report = llm_judge.compare(judge, rater_a, rater_b, sheet)
    report["judge_file"] = str(PRED.relative_to(ROOT))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    lines = [
        f"LLM judge against two human raters ({report['rows']} rows; kappa linear-weighted on "
        "0-2 scales).",
        "",
        "| Scale | Rows | Judge-A exact / kappa | Judge-B exact / kappa | A-B exact / kappa | "
        "Adopt |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for scale, v in report["scales"].items():
        cell = lambda x: f"{x['exact_agreement']} / {x['kappa']}"  # noqa: E731
        lines.append(
            f"| {scale} | {v['A_vs_B']['rows']} | {cell(v['judge_vs_A'])} | "
            f"{cell(v['judge_vs_B'])} | {cell(v['A_vs_B'])} | {'yes' if v['adopt'] else 'no'} |"
        )
    lc = report["length_check"]
    lines += [
        "",
        "Mean accuracy by response length (verbosity check): "
        + "; ".join(f"{k}: judge {v['judge']}, A {v['A']}, B {v['B']}" for k, v in lc.items()),
    ]
    OUT.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return report


def main() -> int:
    """Run the judge or score it."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", choices=["run", "score"])
    parser.add_argument("--tier", default="large")
    args = parser.parse_args()
    if args.step == "run":
        asyncio.run(_run(args.tier))
    else:
        _score()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
