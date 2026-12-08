"""Tests for the chart-appropriateness rubric (objective O8)."""

from __future__ import annotations

import pytest

from analyst.evaluation.chart_check import Shape, appropriate_charts, chart_appropriate, shape_of

COLUMNS = ["geo_name", "period_label", "value", "unit"]


def rows(places: int, periods: int, units: int = 1) -> list[list[object]]:
    return [
        [f"P{p}", f"20{10 + t}", float(p + t), f"u{(p + t) % units}"]
        for p in range(places)
        for t in range(periods)
    ]


def test_shape_counts_places_periods_and_units() -> None:
    assert shape_of(COLUMNS, rows(3, 4)) == Shape(12, 4, 3, 1, True)
    assert shape_of(COLUMNS, rows(2, 2, units=2)).units == 2


@pytest.mark.parametrize(
    ("question", "places", "periods", "chart", "ok"),
    [
        ("Rainfall in Kerala in 2015", 1, 1, "single_value", True),
        ("Rainfall in Kerala in 2015", 1, 1, "bar", False),
        ("Monthly rainfall in Kerala, 2015", 1, 12, "line", True),
        ("Monthly rainfall in Kerala, 2015", 1, 12, "bar", False),
        ("Rainfall in Kerala, 2013-2015", 1, 3, "bar", True),
        ("Which State had the highest unemployment?", 10, 1, "horizontal_bar_sorted", True),
        ("Which State had the highest unemployment?", 10, 1, "bar", False),
        ("Unemployment in Goa and Kerala", 2, 1, "bar", True),
        ("Unemployment in Goa and Kerala", 2, 1, "line", False),
        ("Prices across markets", 40, 1, "bar", False),
        ("Prices across markets", 40, 1, "table_only", True),
        ("Kerala and Goa over five years", 2, 5, "line", True),
        ("Kerala and Goa over five years", 2, 5, "grouped_bar", True),
        ("Ten States over ten years", 10, 10, "line", False),
        ("Ten States over ten years", 10, 10, "table_only", True),
        ("Goa and Kerala in two years", 2, 2, "grouped_bar", True),
    ],
)
def test_rubric(question: str, places: int, periods: int, chart: str, ok: bool) -> None:
    assert chart_appropriate(question, chart, COLUMNS, rows(places, periods))[0] is ok


def test_mixed_units_need_a_table() -> None:
    assert appropriate_charts("x", shape_of(COLUMNS, rows(3, 1, units=2))) == {"table_only"}


def test_table_fallback_for_overlapping_rows_is_accepted() -> None:
    reason = "rows overlap on one chart position; shown as a table"
    assert chart_appropriate("Goa and Kerala", "table_only", COLUMNS, rows(2, 1), reason)[0]
    assert not chart_appropriate("Goa and Kerala", "table_only", COLUMNS, rows(2, 1))[0]
