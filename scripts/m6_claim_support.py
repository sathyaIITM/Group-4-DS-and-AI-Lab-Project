"""Claim support (objective O2) of released answers in saved agent runs, by rule.

    python scripts/m6_claim_support.py --runs outputs/predictions/m5_test_v4_r1.jsonl ... \
        [--out outputs/reports/m6_test/m5_test_claim_support]

For every answered or charted case, ``analyst.tools.claims.check_claims`` checks the narration's
superlatives, directions and comparisons against the result rows, and the places and years it
names against the plan and the result (the same function as the v5 graph node). The rules were
developed on the development runs (``m5_dev_v2_r1``) before this script was run on test runs.

Writes ``<out>.json`` (per run: released answers, answers with at least one decided check,
share supported and aligned, and each failing case with its details) and ``<out>.md``.
Deterministic: saved records only, no model call.
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Any

from analyst.tools.claims import check_claims

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = ROOT / "data" / "processed" / "catalogue.json"


def _windows(case: dict[str, Any]) -> list[tuple[date, date]]:
    return [
        (date.fromisoformat(p["start"][:10]), date.fromisoformat(p["end"][:10]))
        for p in case.get("plan_periods") or []
    ]


def _places(case: dict[str, Any]) -> list[str]:
    return [p.get("name") if isinstance(p, dict) else str(p) for p in case.get("plan_places") or []]


def _district_states(case: dict[str, Any], dataset: str | None) -> list[str]:
    """States of the planned districts and markets, looked up in the table (run records keep
    place names only; the graph node reads them from the place codes)."""
    names = [
        p["name"]
        for p in case.get("plan_places") or []
        if isinstance(p, dict) and p.get("level") in {"district", "market"}
    ]
    path = ROOT / "data" / "processed" / f"obs_{dataset}.parquet"
    if not names or dataset is None or not path.exists():
        return []
    import duckdb

    con = duckdb.connect()
    try:
        rows = con.execute(
            "SELECT DISTINCT geo_state FROM read_parquet(?) WHERE geo_name IN "  # noqa: S608
            f"({', '.join('?' for _ in names)})",
            [str(path), *names],
        ).fetchall()
    finally:
        con.close()
    return [str(r[0]) for r in rows if r[0]]


def score_run(path: Path, catalogue: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Claim and intent checks of every released answer in one run file."""
    cases = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    released = [c for c in cases if c.get("outcome") in {"answered", "charted"}]
    decided = supported = aligned = 0
    failing = []
    for case in released:
        datasets = (case.get("evidence") or {}).get("dataset_ids") or case.get(
            "actual_dataset_ids", []
        )
        descriptors = [
            str(catalogue[d].get(k, ""))
            for d in datasets
            if d in catalogue
            for k in ("title", "source_name", "publisher")
        ]
        dataset = datasets[0] if datasets else None
        if dataset in catalogue:
            table = catalogue[dataset]
            start, end = table.get("coverage_start", "")[:4], table.get("coverage_end", "")[:4]
            descriptors.append(f"{start}-{end}")
        report = check_claims(
            case.get("response") or "",
            case.get("result_columns") or [],
            case.get("result_rows") or [],
            plan_places=_places(case),
            plan_periods=_windows(case),
            descriptors=descriptors,
            plan_states=_district_states(case, dataset),
        )
        decided += report.decided > 0
        supported += report.claims_supported
        aligned += report.intent_aligned
        if not (report.claims_supported and report.intent_aligned):
            failing.append(
                {
                    "id": case.get("id"),
                    "unsupported_claims": report.unsupported_claims,
                    "misaligned_slots": report.misaligned_slots,
                }
            )
    n = len(released)
    return {
        "run": path.name,
        "released_answers": n,
        "with_a_decided_check": decided,
        "claims_supported": supported / n if n else None,
        "intent_aligned": aligned / n if n else None,
        "supported_and_aligned": (n - len(failing)) / n if n else None,
        "failing": failing,
    }


def main() -> int:
    """Score the given runs and write the JSON and Markdown reports."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", nargs="+", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    catalogue = {t["dataset_id"]: t for t in json.loads(CATALOGUE.read_text())["tables"]}
    rows = [score_run(path, catalogue) for path in args.runs]
    lines = [
        "# Claim support of released answers (rule-based, objective O2)",
        "",
        "Generated by `python scripts/m6_claim_support.py`.",
        "",
        "| Run | Released | With a decided check | Claims supported | Intent aligned | Both |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        lines.append(
            f"| {r['run']} | {r['released_answers']} | {r['with_a_decided_check']} | "
            f"{r['claims_supported']:.3f} | {r['intent_aligned']:.3f} | "
            f"{r['supported_and_aligned']:.3f} |"
        )
    report = "\n".join(lines) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.with_suffix(".json").write_text(json.dumps(rows, indent=2) + "\n")
        args.out.with_suffix(".md").write_text(report)
    print(report)
    for r in rows:
        for f in r["failing"]:
            print(r["run"], f)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
