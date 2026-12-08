"""Claim checks and confidence-badge inputs recomputed from saved run records (Milestone 6).

Run records written before v5 carry no claim check or badge; these functions rebuild both from
the record's response, result rows, plan, checks and decisions, with the same rules as the v5
graph nodes (``tools/claims.py``, ``tools/confidence.py``). Records written by v5 keep the badge
the agent showed, and ``badge_of`` returns it as recorded.

One difference is disclosed: a pre-v5 record does not list the plan's assumptions, so their
number is estimated from the assumption phrases of the answer text ("read as", "assumption",
"no period named", "latest").
"""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from analyst.tools.claims import ClaimReport, check_claims
from analyst.tools.confidence import (
    Badge,
    BadgeInputs,
    asks_for_change,
    asks_for_ranking,
    assign_badge,
    flagged_row_count,
    lowest_probability,
    states_direction,
)
from analyst.tools.numbers import Evidence, verify_numbers

PROCESSED = Path("data/processed")
_ASSUMPTION_PHRASES = re.compile(
    r"\b(read as|assum\w*|no period (?:was )?named|latest available|taken as|default)\b", re.I
)


def _windows(case: dict[str, Any]) -> list[tuple[date, date]]:
    return [
        (date.fromisoformat(p["start"][:10]), date.fromisoformat(p["end"][:10]))
        for p in case.get("plan_periods") or []
    ]


def _places(case: dict[str, Any]) -> list[str]:
    return [
        str(p.get("name")) if isinstance(p, dict) else str(p) for p in case.get("plan_places") or []
    ]


def _dataset(case: dict[str, Any]) -> str | None:
    datasets = (case.get("evidence") or {}).get("dataset_ids") or case.get("actual_dataset_ids")
    return datasets[0] if datasets else None


def district_states(case: dict[str, Any], processed: Path = PROCESSED) -> list[str]:
    """States of the planned districts and markets, looked up in the table (records keep place
    names only; the graph node reads the States from the place codes)."""
    names = [
        p["name"]
        for p in case.get("plan_places") or []
        if isinstance(p, dict) and p.get("level") in {"district", "market"}
    ]
    dataset = _dataset(case)
    path = processed / f"obs_{dataset}.parquet"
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


def claims_of(case: dict[str, Any], catalogue: dict[str, dict[str, Any]]) -> ClaimReport:
    """The claim and intent checks of one answered record."""
    dataset = _dataset(case)
    table = catalogue.get(dataset or "", {})
    descriptors = [str(table.get(k, "")) for k in ("title", "source_name", "publisher")]
    start, end = str(table.get("coverage_start", ""))[:4], str(table.get("coverage_end", ""))[:4]
    if start and end:
        descriptors.append(f"{start}-{end}")
    return check_claims(
        case.get("response") or "",
        case.get("result_columns") or [],
        case.get("result_rows") or [],
        plan_places=_places(case),
        plan_periods=_windows(case),
        descriptors=descriptors,
        plan_states=district_states(case),
    )


def _change_stated(case: dict[str, Any]) -> bool:
    """True when the answer states a change: a direction in words, or a number that matches a
    change, difference or share of two result values."""
    response = case.get("response") or ""
    if states_direction(response):
        return True
    columns = case.get("result_columns") or []
    if "value" not in columns:
        return False
    index = columns.index("value")
    from analyst.contracts.common import CellRef

    cells = [
        Evidence(Decimal(str(row[index])), "cell", cell=CellRef(row=i, column="value"))
        for i, row in enumerate(case.get("result_rows") or [])
        if isinstance(row[index], int | float) and not isinstance(row[index], bool)
    ]
    check = verify_numbers(response, cells, recompute_columns={"value"})
    return any(t.matched and t.source == "recomputed" for t in check.trace)


def badge_inputs_of(
    case: dict[str, Any],
    catalogue: dict[str, dict[str, Any]],
    follow_up: bool | None = None,
) -> BadgeInputs:
    """The badge inputs of one answered record (recomputed for records written before v5).
    ``follow_up`` overrides the record's flag (older records do not carry it)."""
    claims = claims_of(case, catalogue)
    if "assumptions" in case:
        assumptions = len(case["assumptions"])
    else:
        assumptions = len(_ASSUMPTION_PHRASES.findall(case.get("response") or ""))
    return BadgeInputs(
        numbers_traced=case.get("number_check_passed") is True,
        claims_supported=claims.claims_supported,
        intent_aligned=claims.intent_aligned,
        flagged_rows=flagged_row_count(
            case.get("result_columns") or [], case.get("result_rows") or []
        ),
        check_caveats=sum(
            1 for c in case.get("checks") or [] if c.get("failure_class") == "caveat"
        ),
        assumptions=assumptions,
        lowest_decision_probability=lowest_probability(case.get("decisions") or []),
        change_unanswered=asks_for_change(case.get("question") or "") and not _change_stated(case),
        follow_up=bool(case.get("follow_up")) if follow_up is None else follow_up,
        ranking_single_row=asks_for_ranking(case.get("question") or "")
        and len(case.get("result_rows") or []) <= 1,
    )


def badge_of(
    case: dict[str, Any], catalogue: dict[str, dict[str, Any]], follow_up: bool | None = None
) -> Badge:
    """The badge the agent showed (v5 records) or the badge the v5 rules give (older records)."""
    if case.get("badge") and case.get("version") in {"v5", "v6"}:
        return case["badge"]  # type: ignore[no-any-return]
    return assign_badge(badge_inputs_of(case, catalogue, follow_up))[0]
