"""Quality and missing-data summary for the Evidence and Data Provenance Report (item P5).

Given the resolved plan of an answer, ``summarise_quality`` selects the observation rows the plan
covers (same indicators, places, periods, categories and total-row rule as the query), and
reports:

- the number of rows used and the count of each ``quality_flag`` among them;
- the rows with a flag other than ``reported`` (capped list: place, period, indicator, flag,
  published text);
- places and periods named in the plan that have no rows in the table;
- months missing inside a monthly window (for example a month the publisher did not release);
- the table's caveats from ``catalogue.json`` and a plain explanation of each flag present.

Everything comes from the data and the catalogue; no model is called. ``summarise_rows`` does the
flag part for a result frame that already carries ``quality_flag``.
"""

from __future__ import annotations

import json
from datetime import date
from functools import cache
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd
from pydantic import Field

from analyst.contracts import Contract
from analyst.contracts.plan import InterpretationPlan

PROCESSED = Path("data/processed")
MAX_FLAGGED = 20

# Meaning of each flag (data contract v1, "Quality flags"), worded for the evidence panel.
FLAG_TEXT: dict[str, str] = {
    "missing_in_source": "The publisher shows no value (a missing-value marker such as NA).",
    "suppressed": (
        "The publisher withheld the value (marked * in NFHS-5), usually for too few cases."
    ),
    "unparsed": "The published text could not be read as a number; no value is used.",
    "out_of_range": "The value lies outside the allowed range; it is kept as published.",
    "inconsistent": (
        "The value breaks an order or sum rule (for example minimum above modal); "
        "kept as published."
    ),
    "implausible": (
        "The value lies outside the believable band for this measure; kept as published."
    ),
    "low_sample_estimate": (
        "Published with a caveat: the estimate rests on few survey cases (marked by NFHS-5)."
    ),
    "revised": "The publisher marks the value as revised.",
    "provisional": "The publisher marks the value as provisional.",
}


class FlaggedRow(Contract):
    """One row used by the answer whose flag is not ``reported``."""

    place: str
    period: str
    indicator_id: str
    flag: str
    published_text: str | None
    value: float | None


class QualitySummary(Contract):
    """Flags, gaps and caveats of the rows behind one answer."""

    dataset_id: str
    rows_used: int
    flag_counts: dict[str, int]
    non_reported: int
    flagged_rows: list[FlaggedRow] = Field(default_factory=list)
    flagged_rows_truncated: bool = False
    missing_places: list[str] = Field(default_factory=list)
    missing_periods: list[str] = Field(default_factory=list)
    missing_months: list[str] = Field(default_factory=list)
    flag_explanations: dict[str, str] = Field(default_factory=dict)
    table_caveats: list[str] = Field(default_factory=list)

    @property
    def has_issues(self) -> bool:
        """True when any flag other than ``reported``, or any gap, affects the answer."""
        return bool(
            self.non_reported or self.missing_places or self.missing_periods or self.missing_months
        )


@cache
def _catalogue(path: Path) -> dict[str, dict[str, Any]]:
    tables = json.loads(path.read_text(encoding="utf-8"))["tables"]
    return {table["dataset_id"]: table for table in tables}


def _quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _in(column: str, values: list[str]) -> str:
    return f"{column} IN ({', '.join(_quote(v) for v in values)})"


def _ident(column: str) -> str:
    if not column.replace("_", "").isalnum():
        raise ValueError(f"invalid column name: {column!r}")
    return f'"{column}"'


def plan_filters(plan: InterpretationPlan, columns: set[str]) -> list[str]:
    """WHERE conditions that select the rows a plan covers, built from the plan only."""
    where: list[str] = []
    if plan.indicators:
        where.append(_in("indicator_id", [i.indicator_id for i in plan.indicators]))
    if plan.places:
        where.append(_in("geo_code", [p.code for p in plan.places]))
    elif plan.all_places_level:
        where.append(f"geo_level = {_quote(plan.all_places_level)}")
    if plan.periods:
        windows = [
            f"(period_start >= TIMESTAMP {_quote(p.start.isoformat())} AND "
            f"period_start <= TIMESTAMP {_quote(p.end.isoformat())})"
            for p in plan.periods
        ]
        where.append("(" + " OR ".join(windows) + ")")
    for column, values in plan.categories.items():
        if column in columns and values:
            where.append(_in(_ident(column), values))
    if plan.exclude_total_rows and "is_total_row" in columns:
        where.append("NOT coalesce(is_total_row, FALSE)")
    return where


def _month_starts(start: date, end: date) -> list[date]:
    months, current = [], date(start.year, start.month, 1)
    while current <= end:
        months.append(current)
        current = date(current.year + (current.month == 12), current.month % 12 + 1, 1)
    return months


def _flag_part(dataset_id: str, rows: pd.DataFrame) -> dict[str, Any]:
    counts = rows["quality_flag"].value_counts().to_dict() if len(rows) else {}
    flagged = rows[rows["quality_flag"] != "reported"] if len(rows) else rows
    flagged_rows = [
        FlaggedRow(
            place=str(r.get("geo_name", "")),
            period=str(r.get("period_label", "")),
            indicator_id=str(r.get("indicator_id", "")),
            flag=str(r["quality_flag"]),
            published_text=None if pd.isna(r.get("value_raw")) else str(r.get("value_raw")),
            value=None if pd.isna(r.get("value")) else float(r["value"]),
        )
        for _, r in flagged.head(MAX_FLAGGED).iterrows()
    ]
    return {
        "dataset_id": dataset_id,
        "rows_used": len(rows),
        "flag_counts": {
            str(k): int(v) for k, v in sorted(counts.items(), key=lambda kv: str(kv[0]))
        },
        "non_reported": len(flagged),
        "flagged_rows": flagged_rows,
        "flagged_rows_truncated": len(flagged) > MAX_FLAGGED,
        "flag_explanations": {f: FLAG_TEXT[f] for f in sorted(map(str, counts)) if f in FLAG_TEXT},
    }


def summarise_rows(dataset_id: str, rows: pd.DataFrame) -> QualitySummary:
    """Flag counts and flagged rows of a frame that has a ``quality_flag`` column."""
    return QualitySummary(**_flag_part(dataset_id, rows))


def summarise_quality(
    plan: InterpretationPlan,
    processed: Path = PROCESSED,
) -> QualitySummary:
    """The quality and missing-data summary of the rows the plan covers (provenance item P5)."""
    path = processed / f"obs_{plan.dataset_id}.parquet"
    if not path.exists():
        raise FileNotFoundError(path)
    con = duckdb.connect()
    try:
        con.execute(f"CREATE VIEW obs AS SELECT * FROM read_parquet({_quote(str(path))})")  # noqa: S608 - quoted path
        columns = {row[0] for row in con.execute("DESCRIBE obs").fetchall()}
        where = plan_filters(plan, columns)
        clause = (" WHERE " + " AND ".join(where)) if where else ""
        rows = con.execute(
            "SELECT geo_name, geo_code, period_label, period_start, indicator_id, value, "  # noqa: S608 - plan values quoted
            f"value_raw, quality_flag FROM obs{clause}"
        ).fetchdf()

        missing_places = [p.name for p in plan.places if p.code not in set(rows["geo_code"])]
        starts: list[date] = [ts.date() for ts in pd.to_datetime(rows["period_start"])]
        missing_periods = [
            p.label for p in plan.periods if not any(p.start <= s <= p.end for s in starts)
        ]
        missing_months: list[str] = []
        for period in plan.periods:
            if period.type != "month" or (period.end - period.start).days < 31:
                continue
            others = plan_filters(plan.model_copy(update={"periods": []}), columns)
            present = {
                row[0]
                for row in con.execute(
                    "SELECT DISTINCT CAST(period_start AS DATE) FROM obs"  # noqa: S608 - quoted
                    + (" WHERE " + " AND ".join(others) if others else "")
                ).fetchall()
            }
            missing_months += [
                m.strftime("%Y-%m")
                for m in _month_starts(period.start, period.end)
                if m not in present
            ]
    finally:
        con.close()

    table = _catalogue(processed / "catalogue.json").get(plan.dataset_id, {})
    return QualitySummary(
        **_flag_part(plan.dataset_id, rows),
        missing_places=missing_places,
        missing_periods=missing_periods,
        missing_months=sorted(set(missing_months)),
        table_caveats=list(table.get("caveats") or []),
    )
