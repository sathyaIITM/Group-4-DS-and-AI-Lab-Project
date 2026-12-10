"""Run the provenance demonstration questions through the agent (Milestone 6, item P9).

    python scripts/m6_run_provenance_demo.py --version v5 --live --yes \
        --out outputs/predictions/m6f4_prov_demo_v5_r1.jsonl
    python scripts/m6_provenance_demo.py \
        --predictions outputs/predictions/m6f4_prov_demo_v5_r1.jsonl

The demonstration set (`data/eval/provenance_demo.v1.jsonl`) names the expected action, quality
flags and gaps of each question but has no gold SQL, so the evaluation runner's gold check rejects
it. This script runs each item through the same per-item code path as
`analyst.evaluation.e2e_eval run` (`_run_case`: one turn per prior turn, run record with the
provenance report), one at a time after the retrieval warm-up, and writes the records in the same
format. Live runs call the hosted model and spend credit (`--live --yes`).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from analyst.evaluation import e2e_eval

SET = Path("data/eval/provenance_demo.v1.jsonl")


def main() -> int:
    """Run every demonstration item and write the run records."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--set", type=Path, default=SET)
    parser.add_argument("--version", default="v5")
    parser.add_argument("--experiment", default="m6_prov_demo")
    parser.add_argument("--member", default="T3")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--yes", action="store_true", help="confirm live calls may spend credit")
    args = parser.parse_args()
    if args.live and not args.yes:
        print("live runs spend credit: add --yes")
        return 2
    # The runner's record copies the scored-set fields; the demonstration items have none.
    defaults = {
        "dataset_ids": [],
        "gold_sql": None,
        "expected_values": [],
        "expected_entities": [],
        "tolerance": 0.005,
        "prior_turns": [],
    }
    items = [
        {**defaults, **item, "eval_set": "provenance_demo"} for item in e2e_eval.load_set(args.set)
    ]
    for item in items:
        if item.get("dataset_id") and not item["dataset_ids"]:
            item["dataset_ids"] = [item["dataset_id"]]
    try:
        from analyst.retrieval.catalogue import warm_up

        warm_up()
    except Exception as error:  # the agent falls back to lexical retrieval and logs it
        print(f"retrieval warm-up failed ({type(error).__name__}); lexical fallback in use")
    rows = [
        e2e_eval._run_case(
            item,
            version=args.version,
            experiment=args.experiment,
            member=args.member,
            live=args.live,
            variant=None,
        )
        for item in items
    ]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("".join(json.dumps(r, default=str) + "\n" for r in rows), encoding="utf-8")
    print(f"{len(rows)} records written to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
