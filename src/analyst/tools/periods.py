"""Calendar and table-aware period resolution for Indian public statistics."""

from __future__ import annotations

import calendar
import re
from collections.abc import Mapping, Sequence
from datetime import date
from typing import Any, Literal, cast

from pydantic import Field

from analyst.contracts import Assumption, Contract, PeriodWindow
from analyst.contracts.common import PeriodType


class PeriodResolution(Contract):
    """A resolved period window or explicit unresolved result with valid options."""

    status: Literal["resolved", "unresolved"]
    window: PeriodWindow | None = None
    assumption: Assumption | None = None
    options: list[str] = Field(default_factory=list)


def _window(kind: str, start_year: int, start_month: int, requested: str) -> PeriodWindow:
    """Return the window of a year that starts in a given month."""
    end_year = start_year + (start_month != 1)
    end_month = 12 if start_month == 1 else start_month - 1
    end_day = calendar.monthrange(end_year, end_month)[1]
    if kind == "calendar_year":
        label = str(start_year)
    else:
        label = f"{start_year}-{(start_year + 1) % 100:02d}"
    return PeriodWindow(
        requested=requested,
        type=cast(PeriodType, kind),
        label=label,
        start=date(start_year, start_month, 1),
        end=date(end_year, end_month, end_day),
    )


def to_survey_year(year: int) -> PeriodWindow:
    """Return the July-to-June survey year beginning in ``year``."""
    return _window("survey_year", year, 7, str(year))


def to_fiscal_year(year: int) -> PeriodWindow:
    """Return the April-to-March fiscal year beginning in ``year``."""
    return _window("fiscal_year", year, 4, f"FY{year % 100:02d}")


def to_agri_year(year: int) -> PeriodWindow:
    """Return the July-to-June agricultural year beginning in ``year``."""
    return _window("agri_year", year, 7, str(year))


# Words that ask for the latest published period (rule sheet D1b; guide D1): never a decline or
# a period question. "today" on a statistical table means the latest period; today's weather
# itself (real-time conditions) is declined by the rainfall exception in the tool nodes.
_NOW_PHRASES = (
    "right now", "now", "currently", "current", "latest", "the latest", "most recent",
    "the most recent", "these days", "at present", "presently", "nowadays", "today",
    "as of now", "at the moment",
)  # fmt: skip
_NOW_MENTION = re.compile(r"^(?:" + "|".join(re.escape(p) for p in _NOW_PHRASES) + r")[?.!]?$")
_NOW_IN_TEXT = re.compile(
    r"\b(?:right now|currently|these days|at present|presently|nowadays|latest|most recent|"
    r"as of now|at the moment|today|now)\b"
)


def is_now_mention(mention: str) -> bool:
    """True for a period mention that only asks for the latest period ("right now", "latest")."""
    return bool(_NOW_MENTION.match(mention.strip().casefold()))


def asks_for_now(text: str) -> bool:
    """True when a message asks for the current or latest value ("... right now?")."""
    return now_phrase(text) is not None


def now_phrase(text: str) -> str | None:
    """The words of a message that ask for the latest value ("right now"), if any."""
    found = _NOW_IN_TEXT.search(text.casefold())
    return found.group(0) if found else None


def latest_complete_period(dataset_id: str, period_type: str, db: Any) -> PeriodWindow:
    """Read the period with the greatest end date from a published observation table."""
    if not re.fullmatch(r"[a-z][a-z0-9_]*", dataset_id):
        raise ValueError("dataset_id must be a lowercase identifier")
    table = f"obs_{dataset_id}"
    query = (
        f"SELECT period_label, period_start, period_end FROM {table} "  # noqa: S608 - identifier validated above
        "WHERE period_type = ? AND period_start IS NOT NULL AND period_end IS NOT NULL "
        "ORDER BY period_end DESC LIMIT 1"
    )
    row = db.execute(
        query,
        [period_type],
    ).fetchone()
    if row is None:
        raise LookupError(f"no {period_type} periods found for {dataset_id}")
    label, start, end = row
    return PeriodWindow(
        requested="latest",
        type=cast(PeriodType, period_type),
        label=str(label),
        start=start.date() if hasattr(start, "date") else start,
        end=end.date() if hasattr(end, "date") else end,
        default_applied="LATEST_PERIOD",
    )


def _catalogue_entry(dataset_id: str, catalogue: Any) -> Mapping[str, Any] | None:
    """Return a dataset's catalogue entry from a mapping or list catalogue."""
    if isinstance(catalogue, Mapping):
        if dataset_id in catalogue and isinstance(catalogue[dataset_id], Mapping):
            return cast(Mapping[str, Any], catalogue[dataset_id])
        tables = catalogue.get("tables", [])
    else:
        tables = getattr(catalogue, "tables", [])
    for table in tables:
        row = table if isinstance(table, Mapping) else getattr(table, "model_dump", lambda: {})()
        if row.get("dataset_id") == dataset_id:
            return row
    return None


def _year_span(text: str) -> tuple[int, int] | None:
    """Read "2019-21", "2019-2021" or "2019\u201321" as (2019, 2021); None for anything else."""
    match = re.fullmatch(r"(\d{4})\s*[-/\u2013]\s*(\d{2}|\d{4})", text.strip())
    if match is None:
        return None
    first, second = int(match.group(1)), int(match.group(2))
    if second < 100:
        second += first - first % 100 + (100 if second < first % 100 else 0)
    return (first, second) if second > first else None


def _survey_round(
    text: str, available_labels: Sequence[str] | None, entry: Mapping[str, Any]
) -> PeriodResolution:
    """Match a survey round by its year span against the labels published in the table."""
    labels = list(available_labels or [])
    span = _year_span(text)
    matches = [label for label in labels if span is not None and _year_span(label) == span]
    matches += [label for label in labels if label.casefold() == text.casefold()]
    matches = list(dict.fromkeys(matches))
    if len(matches) != 1:
        return PeriodResolution(status="unresolved", options=labels[:6])
    label = matches[0]
    first, last = _year_span(label) or (None, None)
    start = entry.get("coverage_start") if len(labels) == 1 else None
    end = entry.get("coverage_end") if len(labels) == 1 else None
    window = PeriodWindow(
        requested=text,
        type="survey_round",
        label=label,
        start=date.fromisoformat(str(start)) if start else date(first or 1900, 1, 1),
        end=date.fromisoformat(str(end)) if end else date(last or 1900, 12, 31),
    )
    return PeriodResolution(status="resolved", window=window)


_FISCAL_WORDS = re.compile(
    r"(?i)\bF\.?Y\.?(?=\s*'?\d|\b)|\b(?:financial\s+year|fiscal\s+year|fiscal)\b"
    r"|\bapr(?:il)?\b\s*(?:\d{4}\s*)?(?:to|till|until|-|\u2013)\s*\bmar(?:ch)?\b"
)
_CALENDAR_WORDS = re.compile(
    r"(?i)\bcalendar\s+year\b|\bCY\s*\d"
    r"|\bjan(?:uary)?\b\s*(?:\d{4}\s*)?(?:to|till|until|-|\u2013)\s*\bdec(?:ember)?\b"
)


def other_year_convention(text: str) -> tuple[str, int] | None:
    """An explicit April-March or January-December year in ``text``, with its first year.

    "FY 2020-21", "financial year 2020-21", "2020-21 (April to March)", "FY21" are April-March
    years starting in 2020; "calendar year 2020" and "January to December 2020" are 2020. None
    when the text names no such convention or no year."""
    fiscal = _FISCAL_WORDS.search(text)
    calendar_ = _CALENDAR_WORDS.search(text)
    if fiscal is None and calendar_ is None:
        return None
    if fiscal is not None:
        span = re.search(r"(\d{4})\s*[-/\u2013]\s*(\d{2}|\d{4})\b", text)
        if span is not None:
            return "fiscal", int(span.group(1))
        short = re.search(r"(?i)\bFY\s*'?(\d{2}|\d{4})\b", text)
        if short is not None:  # FY21 and FY 2021 end in 2021
            ending = int(short.group(1))
            ending += 2000 if ending < 100 else 0
            return "fiscal", ending - 1
        year = re.search(r"\b((?:19|20)\d{2})\b", text)
        return ("fiscal", int(year.group(1))) if year is not None else None
    year = re.search(r"\b((?:19|20)\d{2})\b", text)
    return ("calendar", int(year.group(1))) if year is not None else None


def year_earlier(mention: str) -> str | None:
    """The same period one year earlier, written as the user wrote it: "October 2022" ->
    "October 2021", "2022-10" -> "2021-10", "2022" -> "2021", "2022-23" -> "2021-22". None
    for a mention of another form."""
    text = mention.strip()
    if match := re.fullmatch(r"([A-Za-z]+\.?)\s+(\d{4})", text):
        return f"{match.group(1)} {int(match.group(2)) - 1}"
    if match := re.fullmatch(r"(\d{4})([-/.])(\d{1,2})", text):
        if int(match.group(3)) == (int(match.group(1)) + 1) % 100 and len(match.group(3)) == 2:
            first = int(match.group(1)) - 1  # a year span "2022-23"
            return f"{first}{match.group(2)}{(first + 1) % 100:02d}"
        return f"{int(match.group(1)) - 1}{match.group(2)}{match.group(3)}"
    if re.fullmatch(r"\d{4}", text):
        return str(int(text) - 1)
    return None


def july_june_table(types: set[str], start_month: int | None) -> bool:
    """A table whose only years run July to June (PLFS survey years, agricultural years)."""
    kind = _year_type(types, start_month)
    return (
        kind in {"survey_year", "agri_year"}
        and _start_month(kind, start_month) == 7
        and not types & {"fiscal_year", "calendar_year"}
    )


def overlapping_july_june_years(convention: tuple[str, int]) -> list[str]:
    """The two July-June years that an April-March or January-December year overlaps (E10)."""
    first = convention[1]
    return [f"{year}-{(year + 1) % 100:02d}" for year in (first - 1, first)]


def _month_number(token: str) -> int | None:
    """1-12 for a month name or its abbreviation ("October", "Oct", "Sept"); None otherwise."""
    word = token.casefold().rstrip(".")
    word = "sep" if word == "sept" else word
    for index in range(1, 13):
        if word in {calendar.month_name[index].casefold(), calendar.month_abbr[index].casefold()}:
            return index
    return None


def calendar_date(text: str) -> tuple[date, Assumption | None] | None:
    """A single day written as "2026-10-29", "29/10/2026", "29 October 2026", "29th Oct 2026"
    or "October 29, 2026"; None for anything else or an impossible date. A numeric day-first
    date is read the Indian way (day, month, year), stated when the two could swap."""
    text = text.strip()
    iso = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", text)
    day_first = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})", text)
    worded = re.fullmatch(r"(?i)(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+\.?),?\s+(\d{4})", text)
    month_first = re.fullmatch(r"(?i)([A-Za-z]+\.?)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", text)
    assumption = None
    if iso:
        year, month, day = (int(g) for g in iso.groups())
    elif day_first:
        day, month, year = (int(g) for g in day_first.groups())
        if day <= 12 and day != month:
            assumption = Assumption(
                code="DATE_DMY", text=f"{text} read as day {day}, month {month}, {year}."
            )
    elif worded and (number := _month_number(worded.group(2))) is not None:
        day, month, year = int(worded.group(1)), number, int(worded.group(3))
    elif month_first and (number := _month_number(month_first.group(1))) is not None:
        day, month, year = int(month_first.group(2)), number, int(month_first.group(3))
    else:
        return None
    try:
        return date(year, month, day), assumption
    except ValueError:
        return None


def resolve_period(
    mention: str,
    dataset_id: str,
    catalogue: Any,
    available_labels: Sequence[str] | None = None,
    seasons: Mapping[str, tuple[int, int]] | None = None,
) -> PeriodResolution:
    """Resolve a year, fiscal year, month, monsoon or survey-round period using published
    conventions. ``available_labels`` are the table's survey-round labels and ``seasons`` its
    season codes with first and last month (from its own labels, ``season_codes``), both read
    by the caller; without them the IMD codes are assumed.
    """
    entry = _catalogue_entry(dataset_id, catalogue)
    if entry is None:
        return PeriodResolution(status="unresolved", options=[])
    types = set(entry.get("period_types", []))
    start_month = entry.get("period_start_month")
    text = mention.strip()
    lower = text.casefold()
    if types == {"survey_round"}:
        return _survey_round(text, available_labels, entry)
    if july_june_table(types, start_month) and (convention := other_year_convention(text)):
        # Rule E10: an April-March or January-December year on a July-June table is asked,
        # with the two survey years it overlaps as options; never mapped to one of them.
        options = overlapping_july_june_years(convention)
        return PeriodResolution(status="unresolved", options=options)
    if lower in {"latest", "last year"}:
        # Latest requires querying the data; catalogue metadata alone cannot prove completeness.
        labels = entry.get("latest_periods", {})
        candidate = (
            next((labels[kind] for kind in sorted(types) if kind in labels), None)
            if isinstance(labels, Mapping)
            else None
        )
        if candidate is not None:
            return PeriodResolution(
                status="resolved",
                window=PeriodWindow.model_validate(candidate),
                assumption=Assumption(
                    code="LATEST_PERIOD",
                    text=f"Used the latest complete period: {candidate['label']}",
                ),
            )
        return PeriodResolution(status="unresolved", options=sorted(types))

    known = {k.upper(): v for k, v in (seasons or SEASON_MONTHS).items()}
    codes = "|".join(sorted((re.escape(k) for k in known), key=len, reverse=True))
    coded = (
        re.fullmatch(rf"(?i)(\d{{4}})[\s-]*({codes})|({codes})[\s-]*(\d{{4}})", text)
        if codes
        else None
    )
    if coded and "season" in types:
        # A season in the table's own label form ("2016-JJAS"), which the intent model may copy
        # from the guidance cards (UI test, 18 Nov: it was left unresolved and later months were
        # offered). The codes come from the table's labels, so any seasonal table works.
        year = int(coded.group(1) or coded.group(4))
        code = (coded.group(2) or coded.group(3)).upper()
        first, last = known[code]
        return PeriodResolution(
            status="resolved",
            window=PeriodWindow(
                requested=text,
                type="season",
                label=f"{year}-{code}",
                start=date(year, first, 1),
                end=date(year, last, calendar.monthrange(year, last)[1]),
            ),
        )
    season_match = re.fullmatch(
        r"(?i)(?:(?:the\s+)?(?:monsoon|jjas)(?:\s+season)?(?:\s+of)?\s+(\d{4})"
        r"|(\d{4})\s+(?:monsoon|jjas)(?:\s+season)?)",
        text,
    )
    if season_match and "season" in types:
        year = int(season_match.group(1) or season_match.group(2))
        window = PeriodWindow(
            requested=text,
            type="season",
            # The table's code for June to September (JJAS in the IMD table).
            label=f"{year}-{next((k for k, v in known.items() if v == (6, 9)), 'JJAS')}",
            start=date(year, 6, 1),
            end=date(year, 9, 30),
        )
        return PeriodResolution(
            status="resolved",
            window=window,
            assumption=Assumption(code="D5", text="Monsoon interpreted as June-September (JJAS)."),
        )

    if "date" in types and (day := calendar_date(text)) is not None:
        # A day on a daily table ("2026-10-29" on the mandi table): it had no rule, so the date
        # was asked back with itself as the only option, and the reply was asked again (22 Dec).
        picked, assumption = day
        return PeriodResolution(
            status="resolved",
            window=PeriodWindow(
                requested=text, type="date", label=picked.isoformat(), start=picked, end=picked
            ),
            assumption=assumption,
        )

    numeric = re.fullmatch(r"(\d{4})[-/.](\d{1,2})|(\d{1,2})[-/.](\d{4})", text)
    if numeric and "month" in types:
        # "2020-03" or "3/2020" on a monthly table (the intent model may write CPI's own label
        # form). "2011-12" stays a year span when the table also has yearly periods.
        year = int(numeric.group(1) or numeric.group(4))
        month_no = int(numeric.group(2) or numeric.group(3))
        yearly_types = types & {"survey_year", "fiscal_year", "agri_year"}
        year_span = bool(numeric.group(1)) and month_no == (year + 1) % 100 and bool(yearly_types)
        if 1 <= month_no <= 12 and not year_span:
            text = f"{calendar.month_name[month_no]} {year}"
    month_match = re.fullmatch(r"(?i)([A-Za-z]+)\s+(\d{4})", text)
    if month_match and "month" in types:
        month_token = month_match.group(1).casefold()
        month = next(
            (
                index
                for index in range(1, 13)
                if month_token
                in {
                    calendar.month_name[index].casefold(),
                    calendar.month_abbr[index].casefold(),
                }
            ),
            None,
        )
        if month is None:
            return PeriodResolution(status="unresolved", options=[])
        year = int(month_match.group(2))
        window = PeriodWindow(
            requested=text,
            type="month",
            label=f"{year}-{month:02d}",
            start=date(year, month, 1),
            end=date(year, month, calendar.monthrange(year, month)[1]),
        )
        return PeriodResolution(status="resolved", window=window)

    range_match = re.fullmatch(r"(\d{4})\s*[-/\u2013]\s*(\d{2}|\d{4})", text)
    fiscal_match = re.fullmatch(r"(?i)FY\s*(\d{2}|\d{4})", text)
    if fiscal_match and "fiscal_year" in types:
        ending_year = int(fiscal_match.group(1))
        ending_year += (2000 if ending_year < 50 else 1900) if ending_year < 100 else 0
        window = _window("fiscal_year", ending_year - 1, 4, text)
        return PeriodResolution(status="resolved", window=window)
    year_match = re.fullmatch(r"(\d{4})", text)
    if range_match:
        year = int(range_match.group(1))
        suffix = int(range_match.group(2))
        expected = (year + 1) % 100 if suffix < 100 else year + 1
        if suffix != expected:
            return PeriodResolution(status="unresolved", options=sorted(types))
        kind = _year_type(types, start_month)
        if kind in {"survey_year", "fiscal_year", "agri_year"}:
            month = _start_month(kind, start_month)
            return PeriodResolution(status="resolved", window=_window(kind, year, month, text))
        return PeriodResolution(status="unresolved", options=sorted(types))
    if year_match:
        year = int(year_match.group(1))
        kind = _year_type(types, start_month)
        finer = next((grain for grain in ("month", "date") if grain in types), None)
        if kind is None and finer is not None:
            # A year on a monthly or daily table is the span of its months (or days).
            return PeriodResolution(
                status="resolved",
                window=PeriodWindow(
                    requested=text,
                    type=cast(PeriodType, finer),
                    label=str(year),
                    start=date(year, 1, 1),
                    end=date(year, 12, 31),
                ),
                assumption=Assumption(
                    code="YEAR_SPAN", text=f"{year} read as January to December {year}."
                ),
            )
        if kind == "calendar_year":
            return PeriodResolution(status="resolved", window=_window(kind, year, 1, text))
        if kind in {"survey_year", "agri_year"}:
            month = _start_month(kind, start_month)
            window = _window(kind, year, month, text)
            span = "July-June" if month == 7 else "April-March"
            return PeriodResolution(
                status="resolved",
                window=window,
                assumption=Assumption(
                    code="D7",
                    text=f"{year} read as the {span} year {window.label}, which starts in {year}.",
                ),
            )
        if kind == "fiscal_year":
            return PeriodResolution(
                status="resolved",
                window=_window(kind, year, 4, text),
                assumption=Assumption(
                    code="D7",
                    text="Bare year interpreted as the fiscal year starting in that year.",
                ),
            )
    return PeriodResolution(status="unresolved", options=sorted(types))


def _start_month(kind: str, start_month: int | None) -> int:
    """The table's own year start (GSDP is an April-March year labelled ``survey_year``)."""
    if start_month in {4, 7}:
        return int(start_month)
    return {"survey_year": 7, "fiscal_year": 4, "agri_year": 7}[kind]


# Fallback season codes (IMD) when the caller has not read the table's own labels.
SEASON_MONTHS = {"JF": (1, 2), "MAM": (3, 5), "JJAS": (6, 9), "OND": (10, 12)}


def season_codes(rows: Sequence[tuple[Any, Any, Any]]) -> dict[str, tuple[int, int]]:
    """Season codes of a table from its season rows (label "YYYY-CODE", start, end): the code
    and its first and last month. Labels in another form are skipped."""
    found: dict[str, tuple[int, int]] = {}
    for label, start, end in rows:
        match = re.fullmatch(r"\d{4}-([A-Za-z]+)", str(label))
        if match and start is not None and end is not None:
            found.setdefault(match.group(1).upper(), (start.month, end.month))
    return found


def _year_type(types: set[str], start_month: int | None) -> str | None:
    """Return the period type that matches a year's start month."""
    if start_month == 1 and "calendar_year" in types:
        return "calendar_year"
    if start_month == 4 and "fiscal_year" in types:
        return "fiscal_year"
    if start_month == 7:
        for kind in ("survey_year", "agri_year"):
            if kind in types:
                return kind
    for kind in ("calendar_year", "survey_year", "fiscal_year", "agri_year"):
        if kind in types:
            return kind
    return None


def months_in_window(start: date, end: date) -> list[tuple[int, int]]:
    """Return inclusive (year, month) pairs intersecting a date window."""
    if end < start:
        raise ValueError("end must not precede start")
    year, month = start.year, start.month
    out = []
    while (year, month) <= (end.year, end.month):
        out.append((year, month))
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return out


def quarter_bounds(
    label: str, year_type: Literal["calendar", "fiscal"] = "calendar"
) -> tuple[date, date]:
    """Return inclusive dates for ``YYYY-Qn`` (calendar or April-start fiscal quarters)."""
    match = re.fullmatch(r"(\d{4})\s*[- ]?Q([1-4])", label.strip(), re.IGNORECASE)
    if match is None:
        raise ValueError("quarter label must look like 2024-Q1")
    year, quarter = int(match.group(1)), int(match.group(2))
    first_month = (quarter - 1) * 3 + 1 + (3 if year_type == "fiscal" else 0)
    if first_month > 12:
        year += 1
        first_month -= 12
    last_month = first_month + 2
    end_year = year + (last_month > 12)
    last_month = ((last_month - 1) % 12) + 1
    last_day = calendar.monthrange(end_year, last_month)[1]
    return date(year, first_month, 1), date(end_year, last_month, last_day)
