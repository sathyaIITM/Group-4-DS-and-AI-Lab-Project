"""Milestone 6 reference data: State and UT abbreviations, region lists and unit conversions.

Files (all under ``configs/reference/``):

- ``state_abbreviations.csv``: ``alias,canonical,ambiguous,form,evidence``. The columns
  ``alias,canonical`` match ``place_aliases.csv``, so the file can be passed to
  ``places.alias_candidates`` as is. An ambiguous mention has one row per candidate State and
  ``ambiguous=true``: the agent asks (rule D6c, slot ``place``).
- ``regions.csv``: ``region_id,name,aliases,members,count,fixed,source``. ``fixed=true``: the
  phrase fixes the members (an official list or a count in the question), so the region maps to
  its members with the mapping stated; ``fixed=false``: a candidate list offered in a
  clarification (rule D6d).
- ``units.csv``: ``unit,kind,dimension,base_unit,factor,in_catalogue,surface_forms,source``.
  A value in ``unit`` equals ``value * factor`` in ``base_unit``. Rows of ``kind=scale`` are
  multipliers (lakh, crore, thousand) applied to a number written with that word.

Every function is deterministic and reads only these files and the processed tables.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal
from functools import cache
from pathlib import Path

import pandas as pd

from analyst.tools.places import normalise

REFERENCE = Path("configs/reference")


def _split(value: object) -> list[str]:
    """Split a semicolon list; an empty cell gives an empty list."""
    if not isinstance(value, str) or not value.strip():
        return []
    return [part.strip() for part in value.split(";") if part.strip()]


def _flag(value: object) -> bool:
    return str(value).strip().lower() == "true"


# --- Abbreviations (rule D6c) ---------------------------------------------------------------


@cache
def load_abbreviations(path: Path = REFERENCE / "state_abbreviations.csv") -> pd.DataFrame:
    """The abbreviation table with ``ambiguous`` as a boolean."""
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    frame["ambiguous"] = frame["ambiguous"].map(_flag)
    return frame


@dataclass(frozen=True)
class AbbreviationMatch:
    """The States an abbreviation or short form can mean."""

    mention: str
    candidates: tuple[str, ...]
    ambiguous: bool

    @property
    def canonical(self) -> str | None:
        """The one State when the mention is unambiguous, else None."""
        return self.candidates[0] if not self.ambiguous and len(self.candidates) == 1 else None


def match_abbreviation(mention: str) -> AbbreviationMatch | None:
    """Look up a mention ("UP", "u.p.", "J & K", "NCR"); None when it is not in the file.
    Matching uses the place key of ``places.normalise`` (case, punctuation, spacing)."""
    key = normalise(mention)
    frame = load_abbreviations()
    rows = frame[frame["alias"].map(normalise) == key]
    if rows.empty:
        return None
    candidates = tuple(dict.fromkeys(rows["canonical"]))
    return AbbreviationMatch(
        mention, candidates, bool(rows["ambiguous"].any()) or len(candidates) > 1
    )


# --- Regions (rule D6d) ---------------------------------------------------------------------


@dataclass(frozen=True)
class Region:
    """A named group of States and UTs."""

    region_id: str
    name: str
    aliases: tuple[str, ...]
    members: tuple[str, ...]
    fixed: bool
    source: str


@cache
def load_regions(path: Path = REFERENCE / "regions.csv") -> tuple[Region, ...]:
    """All regions of ``regions.csv``."""
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    return tuple(
        Region(
            region_id=str(row.region_id),
            name=str(row.name),
            aliases=tuple(_split(row.aliases)),
            members=tuple(_split(row.members)),
            fixed=_flag(row.fixed),
            source=str(row.source),
        )
        for row in frame.itertuples(index=False)
    )


_COUNT_WORDS = {
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
}


def _count_in(text: str) -> int | None:
    """A count of States written in a mention ("five southern States", "the 8 NE States")."""
    for token in normalise(text).split():
        if token.isdigit():
            return int(token)
        if token in _COUNT_WORDS:
            return _COUNT_WORDS[token]
    return None


@dataclass(frozen=True)
class RegionMatch:
    """Result of reading a region mention: one fixed list, or candidate lists to offer."""

    mention: str
    region: Region | None
    candidates: tuple[Region, ...]


def _matched_aliases(region: Region, key: str) -> list[str]:
    """Aliases of ``region`` that occur as whole words in the padded mention key."""
    return [alias for alias in region.aliases if f" {normalise(alias)} " in key]


def match_region(mention: str) -> RegionMatch | None:
    """Resolve a region mention (rule D6d); None when no region alias occurs in it.

    The regions whose aliases occur in the mention form the hits (the longest matched alias
    wins: "eastern states" inside "north eastern states" does not count). Their family adds
    every region with an alias that contains a matched alias ("five southern states" contains
    "southern states"). A count in the mention that fits exactly one list of the family picks
    it; otherwise a single fixed region maps; otherwise the family is offered."""
    key = f" {normalise(mention)} "
    regions = load_regions()
    matched = {r.region_id: _matched_aliases(r, key) for r in regions}
    words = {normalise(a) for r in regions for a in matched[r.region_id]}
    # Longest match wins: "eastern states" inside "north eastern states" is not a hit.
    longest = {w for w in words if not any(w != o and f" {w} " in f" {o} " for o in words)}
    hits = [r for r in regions if {normalise(a) for a in matched[r.region_id]} & longest]
    if not hits:
        return None
    family = [
        r
        for r in regions
        if r in hits or any(f" {w} " in f" {normalise(a)} " for a in r.aliases for w in longest)
    ]
    count = _count_in(mention)
    if count is not None:
        by_count = [r for r in family if len(r.members) == count]
        if len(by_count) == 1:
            return RegionMatch(mention, by_count[0], ())
    if len(family) == 1 and family[0].fixed:
        return RegionMatch(mention, family[0], ())
    return RegionMatch(mention, None, tuple(family))


def region_coverage(region: Region, places_in_table: Iterable[str]) -> list[str]:
    """Members of the region that the table lacks (stated in a partial answer)."""
    held = set(places_in_table)
    return [member for member in region.members if member not in held]


# --- Units ----------------------------------------------------------------------------------


@cache
def load_units(path: Path = REFERENCE / "units.csv") -> pd.DataFrame:
    """The unit conversion table."""
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    frame["in_catalogue"] = frame["in_catalogue"].map(_flag)
    return frame


def unit_row(unit: str) -> pd.Series:
    """The row of one catalogue or conversion unit; KeyError when absent."""
    frame = load_units()
    rows = frame[frame["unit"] == unit]
    if rows.empty:
        raise KeyError(unit)
    return rows.iloc[0]


def to_base(value: Decimal | float | int, unit: str) -> tuple[Decimal, str]:
    """Convert a value in ``unit`` to its base unit: 10 ``bale_170kg`` -> (1700, "kg")."""
    row = unit_row(unit)
    return Decimal(str(value)) * Decimal(row["factor"]), str(row["base_unit"])


def same_dimension(unit_a: str, unit_b: str) -> bool:
    """True when two units convert to the same base unit (bales and tonnes are both kg)."""
    return str(unit_row(unit_a)["base_unit"]) == str(unit_row(unit_b)["base_unit"])


def convert(value: Decimal | float | int, from_unit: str, to_unit: str) -> Decimal:
    """Convert between two units of one dimension; ValueError across dimensions."""
    if not same_dimension(from_unit, to_unit):
        raise ValueError(f"cannot convert {from_unit} to {to_unit}")
    base, _ = to_base(value, from_unit)
    return base / Decimal(unit_row(to_unit)["factor"])


def units_for_word(word: str) -> list[str]:
    """Units whose surface forms include ``word`` ("bales" -> both bale units; "lakh" -> lakh)."""
    key = word.strip().casefold()
    frame = load_units()
    return [
        str(row.unit)
        for row in frame.itertuples(index=False)
        if key in {form.casefold() for form in _split(row.surface_forms)}
    ]


_SCALED = re.compile(
    r"(?P<number>\d[\d,]*(?:\.\d+)?)\s*(?P<word>lakh|lakhs|lac|lacs|crore|crores|cr|thousand|"
    r"million|mn|billion|bn)\b",
    re.IGNORECASE,
)


def scaled_numbers(text: str) -> list[tuple[str, Decimal]]:
    """Numbers written with a scale word, as (text, value): "12.5 lakh" -> 1250000."""
    frame = load_units()
    scales = {
        form.casefold(): Decimal(str(row.factor))
        for row in frame[frame["kind"] == "scale"].itertuples(index=False)
        for form in _split(row.surface_forms)
    }
    found = []
    for match in _SCALED.finditer(text):
        number = Decimal(match["number"].replace(",", ""))
        found.append((match.group(0), number * scales[match["word"].casefold()]))
    return found
