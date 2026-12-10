"""Human evaluation of the final agent (Milestone 6, D6 and D8; objectives O2 and O8).

    python scripts/m6_rating.py make --run outputs/predictions/m6_test_v5_r1.jsonl
    python scripts/m6_rating.py score

``make`` draws 100 answers from one v5 test run, stratified by outcome (answered, clarifying,
declined, abstained, other) and by the item's domain, with a fixed seed, and writes to
``data/labels/rating_m6/``: one sheet per rater (identical rows, empty rating columns), the key
(rating id to item id, outcome, domain and badge; not shown to raters) and ``README.md`` with the
scales. Raters work independently and return ``rating_sheet_<rater>_rated.csv``.

``score`` reads the two rated sheets and the key and writes ``outputs/reports/m6_rating/``:
exact agreement and Cohen's kappa per scale (linear weights for the 0-2 scales), the mean of the
two raters per scale, claim support over answered items (O2, target at least 0.95) and chart
appropriateness over answers with a result (O8, target at least 0.90). Disagreements are listed for
adjudication; when ``rating_adjudicated.csv`` exists its values are reported as well.
"""

# ruff: noqa: E501 - the README table for the raters keeps one scale per line
from __future__ import annotations

import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "data" / "labels" / "rating_m6"
OUT = ROOT / "outputs" / "reports" / "m6_rating"
RATERS = ("A", "B")
SCALES = {
    "accuracy_0_2": "ordinal",
    "claims_supported_0_1": "binary",
    "chart_appropriate_0_1": "binary",
    "usefulness_0_2": "ordinal",
}
SHEET_COLUMNS = [
    "rating_id", "earlier_turns", "question", "outcome", "answer", "tables_used", "sql",
    "result_preview", "chart", *SCALES, "note",
]  # fmt: skip
OUTCOME_GROUP = {
    "answered": "answered",
    "charted": "answered",
    "clarifying": "clarifying",
    "declined": "declined",
    "abstained": "abstained",
}
README = """# Human rating of the final agent (Milestone 6)

Each row is one answer of the deployed agent version (v5) to a test question. Rate every row on
your own, without discussing it with the other rater. Leave a cell empty only where the scale says
"empty". Use the `note` column for anything unclear.

| Column | Scale |
| --- | --- |
| `accuracy_0_2` | 2: the response is right for the question (a correct figure, or a correct clarifying question or decline when the data cannot answer); 1: partly right (a figure for a slightly different place, period or measure, or an incomplete list); 0: wrong or misleading |
| `claims_supported_0_1` | Answered rows only (empty otherwise). 1: every number and every statement of fact in the answer is supported by the result rows shown; 0: at least one is not |
| `chart_appropriate_0_1` | Rows with a result only (empty otherwise). 1: the chart (or no chart) suits the result (one value: none; a series over time: line; categories: bar); 0: it does not |
| `usefulness_0_2` | 2: a journalist or student could use the response as it is; 1: usable with effort; 0: not usable |

The SQL and the result preview show what the agent queried and found; the gold answer is not shown.
"""


def _records(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _preview(record: dict[str, Any], limit: int = 8) -> str:
    columns, rows = record.get("result_columns") or [], record.get("result_rows") or []
    if not rows:
        return ""
    lines = [" | ".join(map(str, columns))]
    lines += [" | ".join("" if v is None else str(v) for v in row) for row in rows[:limit]]
    if len(rows) > limit:
        lines.append(f"... {len(rows)} rows in all")
    return "\n".join(lines)


def _prior_turns() -> dict[str, list[str]]:
    """Earlier turns of every evaluation item by id (run records do not store them)."""
    turns: dict[str, list[str]] = {}
    for path in sorted((ROOT / "data" / "eval").glob("*.jsonl")):
        for item in _records(path):
            if isinstance(item, dict) and "id" in item:
                turns.setdefault(item["id"], list(item.get("prior_turns") or []))
    return turns


def make(run: Path, n: int, seed: int) -> None:
    """Draw the stratified sample and write the sheets, the key and the README."""
    records = _records(run)
    prior = _prior_turns()
    strata: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        group = OUTCOME_GROUP.get(record.get("outcome") or "", "other")
        strata[(group, record.get("domain") or "unspecified")].append(record)
    rng = random.Random(seed)  # noqa: S311 - reproducible sampling, not security
    total = len(records)
    chosen: list[dict[str, Any]] = []
    # Proportional allocation with at least one item per stratum, largest remainders first.
    quotas = {k: max(1, int(len(v) * n / total)) for k, v in strata.items()}
    remainders = sorted(strata, key=lambda k: len(strata[k]) * n / total - quotas[k], reverse=True)
    i = 0
    while sum(quotas.values()) < n and i < len(remainders) * 4:
        key = remainders[i % len(remainders)]
        if quotas[key] < len(strata[key]):
            quotas[key] += 1
        i += 1
    while sum(quotas.values()) > n:
        key = max(quotas, key=lambda k: quotas[k])
        quotas[key] -= 1
    for key in sorted(strata):
        pool = sorted(strata[key], key=lambda r: r["id"])
        chosen += rng.sample(pool, min(quotas[key], len(pool)))
    rng.shuffle(chosen)
    DIR.mkdir(parents=True, exist_ok=True)
    rows, key_rows = [], []
    for number, record in enumerate(chosen, start=1):
        rid = f"R{number:03d}"
        answer = record.get("response") or record.get("clarification_text") or ""
        chart = record.get("chart_type") or ""
        if record.get("chart_reason"):
            chart += f" ({record['chart_reason']})"
        rows.append(
            {
                "rating_id": rid,
                "earlier_turns": " || ".join(prior.get(record["id"], [])),
                "question": record["question"],
                "outcome": record.get("outcome") or "",
                "answer": answer,
                "tables_used": ", ".join((record.get("evidence") or {}).get("dataset_ids") or []),
                "sql": record.get("sql") or "",
                "result_preview": _preview(record),
                "chart": chart,
                **dict.fromkeys(SCALES, ""),
                "note": "",
            }
        )
        key_rows.append(
            {
                "rating_id": rid,
                "item_id": record["id"],
                "outcome": record.get("outcome") or "",
                "domain": record.get("domain") or "",
                "badge": record.get("badge") or "",
                "has_result": "1" if record.get("result_rows") else "0",
            }
        )
    for rater in RATERS:
        with (DIR / f"rating_sheet_{rater}.csv").open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=SHEET_COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
    with (DIR / "rating_key.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(key_rows[0]))
        writer.writeheader()
        writer.writerows(key_rows)
    (DIR / "README.md").write_text(README, encoding="utf-8")
    counts = Counter((k["outcome"], k["domain"]) for k in key_rows)
    print(f"{len(rows)} answers from {run.name}; strata: {dict(sorted(counts.items()))}")


def _read(path: Path) -> dict[str, dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return {row["rating_id"]: row for row in csv.DictReader(handle)}


def _value(cell: str) -> int | None:
    cell = (cell or "").strip()
    return int(float(cell)) if cell else None


def score() -> int:
    """Agreement, means, O2 and O8 from the two rated sheets."""
    from sklearn.metrics import cohen_kappa_score

    key = _read(DIR / "rating_key.csv")
    rated = {r: _read(DIR / f"rating_sheet_{r}_rated.csv") for r in RATERS}
    adjudicated_path = DIR / "rating_adjudicated.csv"
    adjudicated = _read(adjudicated_path) if adjudicated_path.exists() else None
    report: dict[str, Any] = {"n": len(key), "scales": {}, "disagreements": []}
    for scale, kind in SCALES.items():
        pairs = [
            (_value(rated["A"][i][scale]), _value(rated["B"][i][scale]), i)
            for i in key
            if i in rated["A"] and i in rated["B"]
        ]
        both = [(a, b, i) for a, b, i in pairs if a is not None and b is not None]
        if not both:
            continue
        a, b = [x[0] for x in both], [x[1] for x in both]
        if len(set(a) | set(b)) > 1:
            kappa: float | str = round(
                float(cohen_kappa_score(a, b, weights="linear" if kind == "ordinal" else None)), 3
            )
        else:
            kappa = "undefined (no variation)"
        report["scales"][scale] = {
            "rated_by_both": len(both),
            "exact_agreement": round(sum(x == y for x, y in zip(a, b, strict=True)) / len(both), 3),
            "kappa": kappa,
            "mean_A": round(sum(a) / len(a), 3),
            "mean_B": round(sum(b) / len(b), 3),
            "mean": round((sum(a) + sum(b)) / (2 * len(a)), 3),
        }
        report["disagreements"] += [
            {"rating_id": i, "scale": scale, "A": x, "B": y} for x, y, i in both if x != y
        ]
        if adjudicated is not None:
            values = [_value(adjudicated[i][scale]) for i in key if i in adjudicated]
            values = [v for v in values if v is not None]
            if values:
                report["scales"][scale]["adjudicated_mean"] = round(sum(values) / len(values), 3)
    for name, scale, target in (
        ("O2_claim_support", "claims_supported_0_1", 0.95),
        ("O8_chart_appropriateness", "chart_appropriate_0_1", 0.90),
    ):
        if scale in report["scales"]:
            value = report["scales"][scale].get("adjudicated_mean", report["scales"][scale]["mean"])
            report[name] = {"value": value, "target": target, "met": value >= target}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "rating_m6.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# Human rating of v5 (Milestone 6)",
        "",
        f"{report['n']} answers, two raters, independently; disagreements: "
        f"{len(report['disagreements'])}.",
        "",
        "| Scale | Rated by both | Exact agreement | Kappa | Mean (A, B) | Mean |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    lines += [
        f"| {s} | {v['rated_by_both']} | {v['exact_agreement']} | {v['kappa']} | "
        f"{v['mean_A']}, {v['mean_B']} | {v.get('adjudicated_mean', v['mean'])} |"
        for s, v in report["scales"].items()
    ]
    for name in ("O2_claim_support", "O8_chart_appropriateness"):
        if name in report:
            r = report[name]
            lines.append(f"\n{name}: {r['value']} (target {r['target']}; met: {r['met']})")
    (OUT / "rating_m6.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


def main() -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="action", required=True)
    make_parser = sub.add_parser("make")
    make_parser.add_argument("--run", type=Path, required=True)
    make_parser.add_argument("--n", type=int, default=100)
    make_parser.add_argument("--seed", type=int, default=0)
    sub.add_parser("score")
    args = parser.parse_args()
    if args.action == "make":
        make(args.run, args.n, args.seed)
        return 0
    return score()


if __name__ == "__main__":
    raise SystemExit(main())
