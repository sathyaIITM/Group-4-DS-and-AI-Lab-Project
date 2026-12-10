"""Tests for the quality and missing-data summary (provenance item P5).

The three published-data cases were checked by hand with direct DuckDB queries on the
observation tables (8 December 2026):

- NFHS-5 Jabalpur district, all 104 indicator rows: 58 reported, 20 low_sample_estimate,
  26 suppressed.
- CPI General index, January-December 2019: April 2019 is not published; 33 rows remain
  (11 months x Rural, Urban, Combined), all reported.
- Mandi Patti APMC (Tarn Taran, Punjab): 54 rows, 7 implausible.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from analyst.contracts import IndicatorRef, Place
from analyst.contracts.common import PeriodWindow
from analyst.contracts.plan import InterpretationPlan
from analyst.evidence.quality import FLAG_TEXT, plan_filters, summarise_quality, summarise_rows

PROCESSED = Path("data/processed")
needs_data = pytest.mark.skipif(
    not (PROCESSED / "obs_cpi_all_india.parquet").exists(), reason="needs the published tables"
)


def plan(
    dataset_id: str,
    indicators: list[str] | None = None,
    places: list[tuple[str, str, str]] | None = None,
    periods: list[tuple[str, str, date, date]] | None = None,
) -> InterpretationPlan:
    """A minimal resolved plan; places are (code, name, level), periods (label, type, start,
    end)."""
    return InterpretationPlan(
        dataset_id=dataset_id,
        obs_table=f"obs_{dataset_id}",
        dataset_version="test",
        indicators=[IndicatorRef(indicator_id=i, label=i, unit="") for i in indicators or []],
        places=[
            Place(requested=name, level=level, code=code, name=name, match="exact")
            for code, name, level in places or []
        ],
        all_places_level=None,
        periods=[
            PeriodWindow(requested=label, type=kind, label=label, start=start, end=end)
            for label, kind, start, end in periods or []
        ],
        categories={},
        operation="lookup",
        order=None,
        limit=None,
        derivations=[],
        exclude_total_rows=False,
        assumptions=[],
        unresolved=[],
    )


@needs_data
def test_nfhs5_district_low_sample_and_suppressed_counts() -> None:
    summary = summarise_quality(
        plan(
            "nfhs5_district_indicators",
            places=[("district:madhya_pradesh/jabalpur", "Jabalpur", "district")],
        )
    )
    assert summary.rows_used == 104
    assert summary.flag_counts == {"low_sample_estimate": 20, "reported": 58, "suppressed": 26}
    assert summary.non_reported == 46
    assert len(summary.flagged_rows) == 20 and summary.flagged_rows_truncated
    assert set(summary.flag_explanations) == {"low_sample_estimate", "suppressed"}
    assert summary.has_issues


@needs_data
def test_cpi_missing_month_inside_a_monthly_window() -> None:
    summary = summarise_quality(
        plan(
            "cpi_all_india",
            indicators=["cpi_general_index"],
            periods=[("2019", "month", date(2019, 1, 1), date(2019, 12, 31))],
        )
    )
    assert summary.rows_used == 33
    assert summary.flag_counts == {"reported": 33}
    assert summary.missing_months == ["2019-04"]
    assert summary.missing_periods == []
    assert summary.table_caveats  # the CPI caveats from catalogue.json
    assert summary.has_issues


@needs_data
def test_mandi_implausible_prices() -> None:
    summary = summarise_quality(
        plan(
            "mandi_daily_prices",
            places=[("market:punjab/tarntaran/patti_apmc", "Patti APMC", "market")],
        )
    )
    assert summary.rows_used == 54
    assert summary.flag_counts == {"implausible": 7, "reported": 47}
    assert all(row.flag == "implausible" for row in summary.flagged_rows)


@needs_data
def test_place_and_period_without_rows_are_listed() -> None:
    summary = summarise_quality(
        plan(
            "cpi_all_india",
            indicators=["cpi_general_index"],
            places=[("national:india", "India", "national"), ("state:kerala", "Kerala", "state")],
            periods=[("2030", "month", date(2030, 1, 1), date(2030, 1, 31))],
        )
    )
    assert "Kerala" in summary.missing_places
    assert summary.missing_periods == ["2030"]
    assert summary.rows_used == 0


def test_filters_come_from_the_plan_only() -> None:
    where = plan_filters(
        plan(
            "x",
            indicators=["a"],
            places=[("state:kerala", "Kerala", "state")],
            periods=[("2019", "month", date(2019, 1, 1), date(2019, 1, 31))],
        ),
        columns={"indicator_id", "geo_code", "period_start"},
    )
    assert where[0] == "indicator_id IN ('a')"
    assert where[1] == "geo_code IN ('state:kerala')"
    assert "2019-01-01" in where[2] and "2019-01-31" in where[2]


def test_quotes_in_values_are_escaped() -> None:
    where = plan_filters(plan("x", indicators=["o'brien"]), columns={"indicator_id"})
    assert where == ["indicator_id IN ('o''brien')"]


def test_summarise_rows_counts_flags_of_a_result_frame() -> None:
    frame = pd.DataFrame(
        {
            "geo_name": ["A", "B", "C"],
            "period_label": ["2020"] * 3,
            "indicator_id": ["x"] * 3,
            "value": [1.0, None, 2.0],
            "value_raw": ["1", "NA", "(2)"],
            "quality_flag": ["reported", "missing_in_source", "low_sample_estimate"],
        }
    )
    summary = summarise_rows("t", frame)
    assert summary.flag_counts == {"low_sample_estimate": 1, "missing_in_source": 1, "reported": 1}
    assert summary.non_reported == 2
    assert summary.flagged_rows[0].value is None


def test_every_contract_flag_has_an_explanation() -> None:
    contract = {
        "unparsed",
        "missing_in_source",
        "suppressed",
        "out_of_range",
        "inconsistent",
        "implausible",
        "low_sample_estimate",
        "revised",
        "provisional",
    }
    assert contract == set(FLAG_TEXT)
