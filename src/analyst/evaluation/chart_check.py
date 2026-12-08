"""Chart appropriateness (objective O8: at least 0.90), judged by a written rubric.

The agent chooses charts with the rules of ``tools/charts.py``. Measuring those choices against
the same rules would be circular, so this rubric is written separately, from common chart
guidance, and reads only the question text and the shape of the result (rows, periods, places,
units), not the plan or the agent's reason:

| Shape of the result | Appropriate charts |
| --- | --- |
| No rows, or no numeric column | table_only |
| One row | single_value, table_only |
| More than one unit | table_only |
| One period, more than 30 places or items | table_only, horizontal_bar_sorted |
| One period, 2-30 items, ranking question with more than 3 items | horizontal_bar_sorted |
| One period, 2-30 items, otherwise | bar, horizontal_bar_sorted |
| One place (or item), 7 or more periods | line |
| One place, 3-6 periods | line, bar |
| One place, 2 periods | bar, single_value (a change), line |
| Several places, 7 or more periods | line (at most 5 places), table_only |
| Several places, 3-6 periods | line (5 places or fewer), grouped_bar (8 or fewer), table_only |
| Several places, 2 periods | grouped_bar (at most 8 places), table_only |

A chart outside its row's set is inappropriate. ``table_only`` where a chart fits is counted as
inappropriate unless the rows could not be drawn without overlap (the agent's own fallback).
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

PERIOD_COLUMNS = ("period_label", "period_start", "year_month", "year", "date")
ENTITY_COLUMNS = ("entity", "geo_name", "place", "commodity_name", "crop", "geo_state", "name")
_RANKING = re.compile(
    r"\b(highest|lowest|most|least|top|bottom|best|worst|richest|poorest|largest|smallest|"
    r"rank\w*|which (?:state|district|market|crop))\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Shape:
    """What the rubric reads from a result."""

    rows: int
    periods: int
    entities: int
    units: int
    numeric: bool


def shape_of(columns: Sequence[str], rows: Sequence[Sequence[Any]]) -> Shape:
    """Rows, distinct periods, distinct places or items, distinct units, and whether a number
    is present."""
    names = list(columns)

    def distinct(candidates: Sequence[str]) -> int:
        column = next((c for c in candidates if c in names), None)
        if column is None:
            return 1 if rows else 0
        i = names.index(column)
        return len({r[i] for r in rows})

    units = distinct(("unit",)) if "unit" in names else 1
    numeric = any(isinstance(v, int | float) and not isinstance(v, bool) for r in rows for v in r)
    return Shape(len(rows), distinct(PERIOD_COLUMNS), distinct(ENTITY_COLUMNS), units, numeric)


def appropriate_charts(question: str, shape: Shape) -> set[str]:
    """The chart types the rubric accepts for a question and result shape."""
    if shape.rows == 0 or not shape.numeric:
        return {"table_only"}
    if shape.rows == 1:
        return {"single_value", "table_only"}
    if shape.units > 1:
        return {"table_only"}
    if shape.periods <= 1:
        if shape.entities > 30:
            return {"table_only", "horizontal_bar_sorted"}
        if _RANKING.search(question) and shape.entities > 3:
            return {"horizontal_bar_sorted"}
        return {"bar", "horizontal_bar_sorted"}
    if shape.entities <= 1:
        if shape.periods >= 7:
            return {"line"}
        if shape.periods >= 3:
            return {"line", "bar"}
        return {"bar", "single_value", "line"}
    allowed = {"table_only"}
    if shape.periods >= 3 and shape.entities <= 5:
        allowed.add("line")
    if shape.periods <= 6 and shape.entities <= 8:
        allowed.add("grouped_bar")
    return allowed


def chart_appropriate(
    question: str,
    chart_type: str,
    columns: Sequence[str],
    rows: Sequence[Sequence[Any]],
    reason: str = "",
) -> tuple[bool, str]:
    """Whether the chart fits the rubric, and the rubric's verdict in words."""
    shape = shape_of(columns, rows)
    allowed = appropriate_charts(question, shape)
    if chart_type in allowed:
        return True, f"{chart_type} fits {shape}"
    if chart_type == "table_only" and "overlap" in reason:
        return True, "table: the rows cannot be drawn without overlap"
    return False, f"{chart_type} for {shape}; expected one of {sorted(allowed)}"
