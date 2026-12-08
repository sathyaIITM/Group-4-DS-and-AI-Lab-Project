"""Deterministic claim-support and intent checks of a narrated answer (objective O2; v5).

The number check (``tools/numbers.py``) already requires every stated number to come from the
result. This module checks what the words claim about those numbers, using the result rows and
the resolved plan only (no model call):

- **Superlatives** ("highest", "lowest", "top"): a place named in such a sentence must hold the
  maximum (or minimum) of the measure in the result, within its period and indicator group.
- **Direction** ("rose", "fell", "increased"): the change between the earliest and latest period
  of a named place (or of the only place) must have that sign.
- **Comparatives** ("higher than", "lower than"): the place named before the phrase must have the
  larger (or smaller) value than the place named after it.
- **Places** (intent): a State or UT named in the narration must be in the plan or in the result.
- **Periods** (intent): a year or survey year named in the narration must fall in a planned
  period or occur in the result.

A check that cannot be decided from the result (no entity column, one row) is not counted. The
result lists the unsupported claims and misaligned slots; ``score`` is the share of decided
checks that passed. Used by the ``verify_claim_support_and_intent`` node and by
``scripts/m6_claim_support.py`` on saved run records.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date
from functools import cache
from pathlib import Path
from typing import Any

# "minimum" and "maximum" are left out: they name measures in the catalogue ("minimum support
# price", Mandi minimum and maximum prices), not ranks.
_MAX_WORDS = ("highest", "largest", "most", "biggest", "greatest", "top", "peak")
_MIN_WORDS = ("lowest", "smallest", "least", "fewest", "bottom")
_UP = ("rose", "increased", "increase", "grew", "risen", "went up", "climbed", "jumped", "up from")
_DOWN = ("fell", "declined", "decreased", "decrease", "dropped", "went down", "down from")
_HIGHER, _LOWER = ("higher than", "greater than", "above"), ("lower than", "below")
_SENTENCE = re.compile(r"(?<=[.;!?])\s+|\n+")
_YEAR_RANGE = re.compile(r"\b((?:19|20)\d{2})\s*[-\u2013/]\s*(\d{2,4})\b")
_YEAR = re.compile(r"\b((?:19|20)\d{2})\b(?![.,]\d)")  # not 1975.0 or 1,975
_ENTITY_COLUMNS = ("geo_name", "entity", "place", "state", "district", "market")
_GROUP_COLUMNS = ("period_label", "period_start", "indicator_id", "sector", "area", "sex")
STATES = Path("configs/reference/states.csv")
SUBDIVISIONS = Path("configs/reference/imd_subdivisions.csv")
ALIASES = (
    Path("configs/reference/place_aliases.csv"),
    Path("configs/reference/subdivision_aliases.csv"),
)


@dataclass
class ClaimReport:
    """Outcome of the claim and intent checks of one narration."""

    checks: list[dict[str, Any]] = field(default_factory=list)
    unsupported_claims: list[str] = field(default_factory=list)
    misaligned_slots: list[str] = field(default_factory=list)

    @property
    def decided(self) -> int:
        """Number of checks that could be decided from the result."""
        return len(self.checks)

    @property
    def claims_supported(self) -> bool:
        """True when no superlative, direction or comparative claim failed."""
        return not self.unsupported_claims

    @property
    def intent_aligned(self) -> bool:
        """True when no place or period outside the plan and the result is named."""
        return not self.misaligned_slots

    @property
    def score(self) -> float | None:
        """Share of decided checks that passed; None when none was decided."""
        return sum(c["passed"] for c in self.checks) / len(self.checks) if self.checks else None

    def add(self, name: str, passed: bool, detail: str, *, slot: str | None = None) -> None:
        """Record one check; a failed claim check names the claim, a failed intent check its
        slot."""
        self.checks.append({"name": name, "passed": passed, "detail": detail})
        if not passed:
            if slot is None:
                self.unsupported_claims.append(detail)
            elif slot not in self.misaligned_slots:
                self.misaligned_slots.append(slot)


def _has(text: str, words: Iterable[str]) -> bool:
    return any(re.search(rf"\b{re.escape(w)}\b", text) for w in words)


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value)


@cache
def _state_names(path: Path = STATES) -> tuple[str, ...]:
    if not path.exists():
        return ()
    lines = path.read_text(encoding="utf-8").splitlines()[1:]
    return tuple(line.rsplit(",", 1)[0].strip() for line in lines if line.strip())


@cache
def _alias_pairs() -> tuple[tuple[str, str], ...]:
    """(alias, canonical) pairs in both directions, case-folded ("odisha" <-> "orissa")."""
    pairs: list[tuple[str, str]] = []
    for path in ALIASES:
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines()[1:]:
            parts = line.split(",")
            if len(parts) >= 2 and parts[0].strip() and parts[1].strip():
                a, b = parts[0].strip().casefold(), parts[1].strip().casefold()
                pairs += [(a, b), (b, a)]
    return tuple(pairs)


@cache
def _subdivision_states() -> dict[str, tuple[str, ...]]:
    """IMD sub-division (case-folded) -> the States it covers, from the reference file."""
    if not SUBDIVISIONS.exists():
        return {}
    out: dict[str, tuple[str, ...]] = {}
    for line in SUBDIVISIONS.read_text(encoding="utf-8").splitlines()[1:]:
        parts = line.split(",")
        if len(parts) >= 2:
            out[parts[0].strip().casefold()] = tuple(x.strip() for x in parts[1].split(";"))
    return out


class _Table:
    """The result rows with their entity, measure and grouping columns located."""

    def __init__(self, columns: Sequence[str], rows: Sequence[Sequence[Any]]) -> None:
        self.columns = list(columns)
        self.rows = [list(r) for r in rows]
        self.value = self._value_index()
        self.entity = next(
            (self.columns.index(c) for c in _ENTITY_COLUMNS if c in self.columns), None
        )
        self.groups = [self.columns.index(c) for c in _GROUP_COLUMNS if c in self.columns]
        self.period = next(
            (self.columns.index(c) for c in ("period_start", "period_label") if c in self.columns),
            None,
        )

    def _value_index(self) -> int | None:
        if "value" in self.columns:
            return self.columns.index("value")
        numeric = [
            i
            for i, name in enumerate(self.columns)
            if not name.endswith(("_id", "_code", "_label", "_name", "_start", "_end"))
            and any(_number(r[i]) is not None for r in self.rows)
        ]
        return numeric[0] if len(numeric) == 1 else None

    @property
    def usable(self) -> bool:
        return self.value is not None and self.entity is not None and len(self.rows) > 1

    def entities_in(self, text: str) -> list[str]:
        """Entities of the result named in the text, in the order they appear."""
        if self.entity is None:
            return []
        names = {str(r[self.entity]) for r in self.rows if r[self.entity] is not None}
        found = []
        for name in names:
            match = re.search(rf"(?<!\w){re.escape(name.casefold())}(?!\w)", text)
            if match:
                found.append((match.start(), name))
        return [name for _, name in sorted(found)]

    def grouped(self) -> dict[tuple[Any, ...], list[list[Any]]]:
        """Rows with a value, grouped by period, indicator and category columns."""
        out: dict[tuple[Any, ...], list[list[Any]]] = {}
        for row in self.rows:
            if self.value is not None and _number(row[self.value]) is not None:
                key = tuple(row[i] for i in self.groups)
                out.setdefault(key, []).append(row)
        return out


def _superlatives(sentence: str, table: _Table, report: ClaimReport) -> None:
    wants_max, wants_min = _has(sentence, _MAX_WORDS), _has(sentence, _MIN_WORDS)
    if not (wants_max or wants_min) or not table.usable:
        return
    named = table.entities_in(sentence)
    if not named or table.value is None or table.entity is None:
        return
    extremes: set[str] = set()
    for rows in table.grouped().values():
        if len(rows) < 2:
            continue
        values = [_number(r[table.value]) or 0.0 for r in rows]
        if wants_max:
            extremes |= {
                str(r[table.entity]) for r in rows if _number(r[table.value]) == max(values)
            }
        if wants_min:
            extremes |= {
                str(r[table.entity]) for r in rows if _number(r[table.value]) == min(values)
            }
    if not extremes:
        return
    if wants_max and wants_min:
        passed = all(name in extremes for name in named)
    else:
        passed = any(name in extremes for name in named)
    word = "highest" if wants_max and not wants_min else "lowest" if wants_min else "extremes"
    report.add("superlative", passed, f"{word}: {', '.join(named)} in '{sentence.strip()}'")


def _period_key(value: Any) -> Any:
    return str(value)


def _direction(sentence: str, table: _Table, report: ClaimReport) -> None:
    up, down = _has(sentence, _UP), _has(sentence, _DOWN)
    if up == down or table.value is None or table.period is None:
        return
    entity = table.entity
    named = table.entities_in(sentence)
    if not named and entity is not None:
        distinct = {str(r[entity]) for r in table.rows}
        named = list(distinct) if len(distinct) == 1 else []
    signs = []
    targets: list[str | None] = list(named) if named else ([None] if entity is None else [])
    for name in targets:
        rows = [
            r
            for r in table.rows
            if (entity is None or str(r[entity]) == name) and _number(r[table.value]) is not None
        ]
        periods = sorted({_period_key(r[table.period]) for r in rows})
        if len(periods) < 2:
            continue
        mentioned = [p for p in periods if p.casefold() in sentence]
        first, last = (
            (mentioned[0], mentioned[-1]) if len(mentioned) >= 2 else (periods[0], periods[-1])
        )
        a = [_number(r[table.value]) for r in rows if _period_key(r[table.period]) == first]
        b = [_number(r[table.value]) for r in rows if _period_key(r[table.period]) == last]
        if len(a) == 1 and len(b) == 1 and a[0] is not None and b[0] is not None:
            signs.append((b[0] > a[0]) - (b[0] < a[0]))
    if not signs:
        return
    passed = any(s == (1 if up else -1) for s in signs)
    word = "rise" if up else "fall"
    report.add("direction", passed, f"{word} in '{sentence.strip()}'")


def _comparative(sentence: str, table: _Table, report: ClaimReport) -> None:
    for phrases, sign in ((_HIGHER, 1), (_LOWER, -1)):
        for phrase in phrases:
            match = re.search(rf"\b{phrase}\b", sentence)
            if not match or not table.usable:
                continue
            before = table.entities_in(sentence[: match.start()])
            after = table.entities_in(sentence[match.end() :])
            if not before or not after or table.value is None or table.entity is None:
                continue
            for rows in table.grouped().values():
                values = {str(r[table.entity]): _number(r[table.value]) for r in rows}
                a, b = values.get(before[-1]), values.get(after[0])
                if a is None or b is None:
                    continue
                passed = (a > b) if sign == 1 else (a < b)
                report.add(
                    "comparative",
                    passed,
                    f"{before[-1]} {phrase} {after[0]} in '{sentence.strip()}'",
                )
                return


def _places(
    text: str,
    plan_places: Iterable[str],
    table: _Table,
    report: ClaimReport,
    plan_states: Iterable[str] = (),
    descriptors: Iterable[str] = (),
) -> None:
    plan_places = list(plan_places)
    cells = [str(c) for r in table.rows for c in r if isinstance(c, str)]
    # A sub-division answer may state the States it covers (rules D6, D6b).
    covered = [
        state
        for name in [*plan_places, *cells]
        for state in _subdivision_states().get(name.casefold(), ())
    ]
    # A place named in the plan's stated assumptions is allowed: a region's members that the
    # table lacks are named in its note (rule D6d; R10, 9 Dec: Delhi in the Hindi-speaking States).
    allowed = " | ".join(
        x.casefold() for x in [*plan_places, *plan_states, *cells, *covered, *descriptors]
    )
    for name in _state_names():
        key = name.casefold()
        if not re.search(rf"(?<!\w){re.escape(key)}(?!\w)", text) or key in allowed:
            continue
        if any(a == key and b in allowed for a, b in _alias_pairs()):
            continue
        report.add(
            "place", False, f"{name} is named but not planned or in the result", slot="place"
        )
        return
    if plan_places or table.entity is not None:
        report.add("place", True, "places named are planned or in the result", slot="place")


def _years_of(windows: Iterable[tuple[date, date]]) -> set[int]:
    years: set[int] = set()
    for start, end in windows:
        years |= set(range(start.year, end.year + 1))
    return years


def _periods(
    text: str,
    plan_periods: Iterable[tuple[date, date]],
    table: _Table,
    report: ClaimReport,
    descriptors: Sequence[str] = (),
) -> None:
    allowed = _years_of(plan_periods)
    values = {
        int(v) for r in table.rows for c in r if (v := _number(c)) is not None and v == int(v)
    }
    quoted = " ".join(descriptors).casefold()
    for row in table.rows:
        for cell in row:
            if isinstance(cell, str):
                allowed |= {int(y) for y in _YEAR.findall(cell)}
    if not allowed:
        return
    named: set[int] = set()
    for match in _YEAR_RANGE.finditer(text):
        if match.group(0) not in quoted:  # a range quoted from the source title
            named.add(int(match.group(1)))
    for match in _YEAR.finditer(_YEAR_RANGE.sub(" ", re.sub(r"base\s+(?:19|20)\d{2}", " ", text))):
        if match.group(1) not in quoted:
            named.add(int(match.group(1)))
    outside = sorted(y for y in named if y not in allowed and y not in values)
    if outside:
        report.add(
            "period", False, f"years {outside} are outside the plan and the result", slot="period"
        )
    elif named:
        report.add("period", True, "years named are planned or in the result", slot="period")


def check_claims(
    narration: str,
    columns: Sequence[str],
    rows: Sequence[Sequence[Any]],
    *,
    plan_places: Iterable[str] = (),
    plan_periods: Iterable[tuple[date, date]] = (),
    descriptors: Iterable[str] = (),
    plan_states: Iterable[str] = (),
) -> ClaimReport:
    """Run the claim and intent checks on one narration against its result and plan.

    ``descriptors`` (indicator labels, source title) are removed from the text first, so that
    "persons aged 15+" or a source title's year range is not read as a claim. ``plan_states``
    are the States of planned districts or markets, which the answer may name."""
    descriptors = [d for d in descriptors if d]
    text = narration.casefold()
    for descriptor in descriptors:
        text = text.replace(descriptor.casefold(), " ")
    table = _Table(columns, rows)
    report = ClaimReport()
    for sentence in _SENTENCE.split(text):
        if not sentence.strip():
            continue
        _superlatives(sentence, table, report)
        _direction(sentence, table, report)
        _comparative(sentence, table, report)
    _places(text, list(plan_places), table, report, list(plan_states), descriptors)
    _periods(text, list(plan_periods), table, report, descriptors)
    return report
