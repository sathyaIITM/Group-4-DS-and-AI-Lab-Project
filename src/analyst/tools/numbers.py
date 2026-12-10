"""Check narrated numbers against executed evidence and record where each number comes from.

Every number the narration states (other than periods, unit denominators and descriptor
numbers such as "aged 15+") must match a result cell or a derived value. A match accepts:

- the relative and absolute tolerances (0.5%, 0.01);
- rounding to the precision the number is written in ("4.7 lakh" covers 4.65 to 4.75 lakh),
  capped at 2% of the number so that coarse numbers cannot match loosely;
- scale words (thousand, lakh, crore, million) and mass units: a result in bales of 170 kg,
  quintals or tonnes is compared in kilograms when the narration converts it
  (``configs/reference/units.csv``);
- a percentage change, difference or share recomputed from two result cells, when the narration
  states one that the plan did not ask to derive (Milestone 5: a derived inflation figure was
  rejected). The formula and the input cells are recorded.

The result is a ``NumberCheck`` whose ``trace`` names the source of every checked number
(Evidence and Data Provenance Report, item P7).
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from itertools import permutations
from typing import Any, Literal

from analyst.contracts.checks import NumberCheck, NumberTrace
from analyst.contracts.common import CellRef
from analyst.tools.units import convert_unit, parse_numbers

ROUNDING_CAP = Decimal("0.02")  # rounding may never widen the match beyond 2% of the number
MAX_RECOMPUTE_CELLS = 60  # pairs of cells considered for recomputed changes and shares
_SCALES = {"thousand", "lakh", "crore", "million"}
_MASS = {"kg", "quintal", "tonne"}


@dataclass(frozen=True)
class Evidence:
    """One number the narration may state, with where it comes from."""

    value: Decimal
    source: Literal["cell", "derived", "recomputed"] = "cell"
    cell: CellRef | None = None
    derived_id: str | None = None
    formula: str | None = None
    inputs: tuple[CellRef, ...] = field(default_factory=tuple)
    unit: str | None = None  # catalogue unit of the value (``indicator_units``)


def _as_decimal(value: Any) -> Decimal | None:
    """Return a value as a Decimal, or None if it is not numeric."""
    if value is None or isinstance(value, bool):
        return None
    try:
        return Decimal(str(value).replace(",", ""))
    except (InvalidOperation, ValueError):
        return None


def _step(text: str) -> Decimal:
    """The rounding step of a number as written: "4.7" -> 0.1; "470,000" -> 10,000; "12" -> 1."""
    digits = "".join(c for c in text if c.isdigit() or c == ".")
    if "." in digits:
        return Decimal(1).scaleb(-len(digits.split(".", 1)[1]))
    stripped = digits.rstrip("0")
    zeros = len(digits) - len(stripped) if stripped else 0
    return Decimal(1).scaleb(zeros)


def _mass_kg(unit: str | None) -> Decimal | None:
    """Kilograms per unit for a catalogue or narration mass unit, else None."""
    if unit is None:
        return None
    if unit in _MASS:
        return convert_unit(1, unit, "kg")
    try:
        from analyst.tools.reference_data import unit_row

        row = unit_row(unit)
    except (KeyError, FileNotFoundError, ImportError):
        return None
    return Decimal(str(row["factor"])) if row["base_unit"] == "kg" else None


def _forms(
    mention_value: Decimal, unit_hint: str | None, mass_after: str | None
) -> list[tuple[Decimal, str | None, Decimal, str | None]]:
    """The values a mention may stand for: (value, space, scale factor, conversion note).

    ``space`` is None for the number as written or scaled to units, and "kg" for a mass."""
    forms: list[tuple[Decimal, str | None, Decimal, str | None]] = [
        (mention_value, None, Decimal(1), None)
    ]
    scale = Decimal(1)
    if unit_hint in _SCALES or unit_hint == "persons":
        scale = convert_unit(1, unit_hint, "persons")
        forms.append((mention_value * scale, None, scale, f"{unit_hint} = {scale}"))
    elif unit_hint in {"lakh_inr", "crore_inr", "inr"}:
        scale = convert_unit(1, unit_hint, "inr")
        forms.append((mention_value * scale, None, scale, f"{unit_hint} = {scale} INR"))
    mass = mass_after or (unit_hint if unit_hint in _MASS else None)
    if mass is not None:
        kg = convert_unit(1, mass, "kg")
        forms.append((mention_value * scale * kg, "kg", scale * kg, f"{mass} = {kg} kg"))
    return forms


def _recomputed(cells: list[Evidence]) -> list[Evidence]:
    """Changes, differences and shares between pairs of result cells of one measure."""
    pool = [c for c in cells if c.cell is not None][:MAX_RECOMPUTE_CELLS]
    out: list[Evidence] = []
    for a, b in permutations(pool, 2):
        if a.cell is None or b.cell is None:  # pool holds cells only; keeps the type checker exact
            continue
        ref_a, ref_b = f"r{a.cell.row}:{a.cell.column}", f"r{b.cell.row}:{b.cell.column}"
        inputs = (a.cell, b.cell)
        difference = b.value - a.value
        out.append(
            Evidence(abs(difference), "recomputed", formula=f"|{ref_b} - {ref_a}|", inputs=inputs)
        )
        if a.value != 0:
            change = difference / a.value * 100
            out.append(
                Evidence(
                    abs(change),
                    "recomputed",
                    formula=f"|({ref_b} - {ref_a}) / {ref_a} x 100|",
                    inputs=inputs,
                )
            )
        if b.value != 0 and 0 < a.value <= b.value:
            out.append(
                Evidence(
                    a.value / b.value * 100,
                    "recomputed",
                    formula=f"{ref_a} / {ref_b} x 100",
                    inputs=inputs,
                )
            )
    return out


def _match(
    mention_value: Decimal,
    text: str,
    unit_hint: str | None,
    mass_after: str | None,
    evidence: list[Evidence],
    relative: Decimal,
    absolute: Decimal,
) -> tuple[Evidence, Decimal, str | None, Decimal] | None:
    """The first evidence the mention matches, its value, the conversion and the tolerance."""
    step = _step(text)
    for value, space, factor, note in _forms(mention_value, unit_hint, mass_after):
        rounding = min(step * factor / 2, abs(value) * ROUNDING_CAP)
        tolerance = max(absolute, abs(value) * relative, rounding)
        for item in evidence:
            target = item.value
            conversion = note
            if space == "kg":
                kg = _mass_kg(item.unit)
                if kg is None:
                    continue
                target = item.value * kg
                conversion = f"{note}; {item.unit} = {kg} kg"
            if abs(value - target) <= tolerance:
                return item, target, conversion, tolerance
    return None


def _evidence_list(evidence: list[Any] | dict[str, Any]) -> list[Evidence]:
    raw = list(evidence.values()) if isinstance(evidence, dict) else list(evidence)
    out: list[Evidence] = []
    for value in raw:
        if isinstance(value, Evidence):
            out.append(value)
        elif (number := _as_decimal(value)) is not None:
            out.append(Evidence(number))
    return out


def verify_numbers(
    narration: str,
    evidence: list[Any] | dict[str, Any],
    *,
    relative_tolerance: Decimal = Decimal("0.005"),
    absolute_tolerance: Decimal = Decimal("0.01"),
    descriptors: list[str] | tuple[str, ...] = (),
    recompute_columns: Collection[str] = (),
) -> NumberCheck:
    """Require each non-period numeric claim to match a result or derived evidence value.

    ``evidence`` holds plain numbers or ``Evidence`` items (with their cell or derived id and
    unit). ``descriptors`` are definitional texts (indicator labels, source title, places,
    categories, stated assumptions): a bare number that occurs in them ("persons aged 15+")
    describes the measure and is not a claim; a number with a unit or a percent sign is always
    checked. A number that matches nothing else is compared with changes, differences and
    shares of pairs of result cells in ``recompute_columns`` (the measure column; empty: none).
    """
    if relative_tolerance < 0 or absolute_tolerance < 0:
        raise ValueError("tolerances must be non-negative")
    described = {m.value for text in descriptors for m in parse_numbers(text) if not m.is_period}
    supported = _evidence_list(evidence)
    recomputed: list[Evidence] | None = None
    matched: list[str] = []
    unmatched: list[str] = []
    trace: list[NumberTrace] = []
    for mention in parse_numbers(narration):
        if mention.is_period or mention.is_reference:
            continue
        if mention.unit_hint is None and mention.value in described:
            continue
        args = (relative_tolerance, absolute_tolerance)
        found = _match(
            mention.value, mention.text, mention.unit_hint, mention.mass_after, supported, *args
        )
        if found is None and recompute_columns:
            if recomputed is None:
                recomputed = _recomputed(
                    [
                        e
                        for e in supported
                        if e.source == "cell"
                        and e.cell is not None
                        and e.cell.column in recompute_columns
                    ]
                )
            found = _match(
                mention.value,
                mention.text,
                mention.unit_hint,
                mention.mass_after,
                recomputed,
                *args,
            )
        if found is None:
            unmatched.append(mention.text)
            trace.append(NumberTrace(text=mention.text, value=mention.value, matched=False))
            continue
        item, target, conversion, tolerance = found
        matched.append(mention.text)
        trace.append(
            NumberTrace(
                text=mention.text,
                value=mention.value,
                matched=True,
                source=item.source,
                cell=item.cell,
                derived_id=item.derived_id,
                formula=item.formula,
                inputs=list(item.inputs),
                conversion=conversion,
                evidence_value=target,
                tolerance=tolerance,
            )
        )
    return NumberCheck(
        passed=not unmatched,
        matched=matched,
        unmatched=unmatched,
        unit_or_direction_errors=[],
        trace=trace,
    )
