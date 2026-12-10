"""Rule E10 (Milestone 6): an April-March or January-December year asked of a July-June table.

The agent asks, slot `period`, with the two overlapping survey years as options; it never maps
the year to one of them (M5 test failure class 4, published example: Assam, FY 2020-21).
"""

from __future__ import annotations

from datetime import date
from typing import Any

import pytest

from analyst.agents.stubs import stub_plan
from analyst.agents.tool_nodes import _other_year_convention
from analyst.contracts.common import PeriodWindow
from analyst.tools.periods import (
    july_june_table,
    other_year_convention,
    overlapping_july_june_years,
    resolve_period,
)

PLFS = {"dataset_id": "plfs", "period_types": ["survey_year"], "period_start_month": 7}
GSDP = {"dataset_id": "gsdp", "period_types": ["survey_year"], "period_start_month": 4}
CPI = {"dataset_id": "cpi", "period_types": ["month", "calendar_year"]}
CATALOGUE: dict[str, Any] = {"plfs": PLFS, "gsdp": GSDP, "cpi": CPI}


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("FY 2020-21", ("fiscal", 2020)),
        ("financial year 2020-21", ("fiscal", 2020)),
        ("2020-21 (April to March)", ("fiscal", 2020)),
        ("Assam ka unemployment rate FY 2020-21 (April to March)?", ("fiscal", 2020)),
        ("FY21", ("fiscal", 2020)),
        ("FY 2021", ("fiscal", 2020)),
        ("April 2020 to March 2021", ("fiscal", 2020)),
        ("calendar year 2020", ("calendar", 2020)),
        ("January to December 2020", ("calendar", 2020)),
        ("Jan-Dec 2019", ("calendar", 2019)),
        ("2020-21", None),
        ("2020", None),
        ("July 2020", None),
        ("unemployment in Kerala in 2021-22", None),
    ],
)
def test_explicit_year_conventions_are_read(text: str, expected: tuple[str, int] | None) -> None:
    assert other_year_convention(text) == expected


def test_the_overlapping_survey_years_are_offered() -> None:
    assert overlapping_july_june_years(("fiscal", 2020)) == ["2019-20", "2020-21"]
    assert overlapping_july_june_years(("calendar", 2020)) == ["2019-20", "2020-21"]


def test_only_july_june_tables_are_affected() -> None:
    assert july_june_table({"survey_year"}, 7)
    assert july_june_table({"agri_year"}, None)
    assert not july_june_table({"survey_year"}, 4)  # GSDP: an April-March year
    assert not july_june_table({"month", "calendar_year"}, None)


@pytest.mark.parametrize(
    "mention", ["FY 2020-21", "calendar year 2020", "April 2020 to March 2021"]
)
def test_an_explicit_year_on_the_plfs_table_is_asked(mention: str) -> None:
    resolution = resolve_period(mention, "plfs", CATALOGUE)
    assert resolution.status == "unresolved"
    assert resolution.options == ["2019-20", "2020-21"]


def test_survey_years_and_bare_years_still_resolve_on_the_plfs_table() -> None:
    assert resolve_period("2020-21", "plfs", CATALOGUE).window.label == "2020-21"  # type: ignore[union-attr]
    bare = resolve_period("2020", "plfs", CATALOGUE)
    assert bare.status == "resolved" and bare.assumption is not None  # rule D7, stated


def test_a_fiscal_year_on_an_april_march_table_is_not_asked() -> None:
    assert resolve_period("FY 2020-21", "gsdp", CATALOGUE).options != ["2019-20", "2020-21"]


def _survey_plan() -> Any:
    window = PeriodWindow(
        requested="2020-21",
        type="survey_year",
        label="2020-21",
        start=date(2020, 7, 1),
        end=date(2021, 6, 30),
    )
    return stub_plan("plfs").model_copy(update={"periods": [window], "unresolved": []})


def test_a_fiscal_year_written_as_a_survey_year_by_the_intent_step_is_asked() -> None:
    question = "Assam ka unemployment rate FY 2020-21 (April to March)?"
    plan = _other_year_convention(_survey_plan(), question, PLFS)
    assert plan.periods == []
    [slot] = plan.unresolved
    assert (slot.slot, slot.options) == ("period", ["2019-20", "2020-21"])


def test_a_survey_year_question_and_a_clarification_reply_are_not_asked() -> None:
    plain = _other_year_convention(_survey_plan(), "Unemployment in Assam in 2020-21?", PLFS)
    assert plain.unresolved == [] and len(plain.periods) == 1
    reply = (
        "Assam unemployment FY 2020-21 (April to March)?\n"
        "Clarification asked: Which survey year?\nAnswer: 2020-21"
    )
    answered = _other_year_convention(_survey_plan(), reply, PLFS)
    assert answered.unresolved == [] and len(answered.periods) == 1


def test_other_tables_are_not_changed() -> None:
    plan = _survey_plan()
    assert _other_year_convention(plan, "GSDP of Assam in FY 2020-21", GSDP) == plan
