"""Deterministic checks and the number check (design document Section 4.5)."""

from decimal import Decimal
from typing import Literal

from pydantic import Field

from analyst.contracts.common import Caveat, CellRef, Contract

FailureClass = Literal["none", "caveat", "query_fault", "empty_result", "data_absent"]


class CheckOutcome(Contract):
    """Result of one consistency check on a query result, with what was expected and observed."""

    name: str
    passed: bool
    failure_class: FailureClass
    expected: str | None
    observed: str | None
    detail: str


class CheckReport(Contract):
    """All check outcomes for a result, the overall verdict, caveats and a hint for a retry."""

    outcomes: list[CheckOutcome]
    verdict: Literal["pass", "pass_with_caveats", "query_fault", "empty_result", "data_absent"]
    caveats: list[Caveat]
    retry_hint: str | None


class NumberTrace(Contract):
    """Where one narrated number comes from (Evidence and Data Provenance Report, item P7).

    ``source`` is ``cell`` (a result cell), ``derived`` (a value the plan asked to derive),
    ``recomputed`` (a change, difference or share recomputed from two result cells because the
    narration states it without a requested derivation), or None when nothing matches.
    """

    text: str
    value: Decimal
    matched: bool
    source: Literal["cell", "derived", "recomputed"] | None = None
    cell: CellRef | None = None
    derived_id: str | None = None
    formula: str | None = None
    inputs: list[CellRef] = Field(default_factory=list)
    conversion: str | None = None
    evidence_value: Decimal | None = None
    tolerance: Decimal | None = None


class NumberCheck(Contract):
    """Whether every number in the narration matches the result or a derived value."""

    passed: bool
    matched: list[str]
    unmatched: list[str]
    unit_or_direction_errors: list[str]
    trace: list[NumberTrace] = Field(default_factory=list)
