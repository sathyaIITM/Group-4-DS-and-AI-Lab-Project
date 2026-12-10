"""End-to-end confidence badge of an answer (v5; objective O3 for the user-facing confidence).

The badge is assigned by rules that a reader can check, and its probability is the success rate
of answers with that badge on the development items (``configs/confidence_badge.json``, written
by ``scripts/m6_fit_badge.py``), so it is calibrated on development data by construction; its
calibration error is measured on held-out runs.

- ``not_verified``: a number in the answer is not traced to the result, a claim is unsupported,
  the narration names a place or period outside the plan and the result, or the question asks
  for a change or difference and the answer states none.
- ``verified_with_caveats``: every check passed, but the answer rests on something the reader
  should weigh: rows flagged by the publisher or the pipeline (missing, suppressed, low sample,
  implausible), a result check that passed with caveats, an assumption or default the agent
  applied (latest period, a place mapping), a routing decision taken with low confidence, a
  follow-up turn (the answer depends on reading the earlier turn), or a ranking question answered
  from a single row (the comparison is not shown).
- ``verified``: every check passed and none of the above applies.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass, field
from functools import cache
from pathlib import Path
from typing import Any, Literal

Badge = Literal["not_verified", "verified", "verified_with_caveats"]
BADGES: tuple[Badge, ...] = ("verified", "verified_with_caveats", "not_verified")
BADGE_TABLE = Path("configs/confidence_badge.json")
LOW_DECISION_PROBABILITY = 0.80  # a routing decision below this is a caveat

# What the user sees (decision of 8 December 2026): the badge states which checks passed and
# why, never "verified" as a promise of correctness, and no probability. On held-out runs the
# probability fitted on development runs was not calibrated (ECE 0.13-0.14 against a target of
# 0.10), and answers whose checks all passed could still answer a different question than asked.
DISPLAY_LABELS: dict[str, str] = {
    "verified": "Checks passed",
    "verified_with_caveats": "Checks passed: read the notes",
    "not_verified": "Not verified",
}
_CHANGE_QUESTION = re.compile(
    # "rose", "fell" are left out: "how much rain fell" asks for a level, not a change.
    r"\b(chang\w*|differen\w*|grow\w*|growth|increas\w*|decreas\w*|declin\w*|inflation|"
    r"how much (?:more|less|higher|lower))\b",
    re.IGNORECASE,
)
_RANKING_QUESTION = re.compile(
    r"\b(highest|lowest|most|least|top|bottom|best|worst|richest|poorest|largest|smallest|"
    r"rank\w*|which (?:state|district|market))\b",
    re.IGNORECASE,
)


def asks_for_change(question: str) -> bool:
    """True when the question asks for a change, difference, growth or inflation."""
    return bool(_CHANGE_QUESTION.search(question))


_DIRECTION = re.compile(
    r"\b(rose|risen|increased|grew|went up|climbed|fell|fallen|declined|decreased|dropped|"
    r"went down|unchanged|no change|chang(?:e|ed) by|(?:percentage|per cent|percent) change|"
    r"difference (?:of|was|is)|inflation (?:of|was|is))\b",
    re.IGNORECASE,
)


def states_direction(answer: str) -> bool:
    """True when the answer states a change in words ("fell from 9% to 8%", "changed by
    -1.56 percent")."""
    return bool(_DIRECTION.search(answer))


def asks_for_ranking(question: str) -> bool:
    """True when the question asks for a ranking or an extreme."""
    return bool(_RANKING_QUESTION.search(question))


@dataclass(frozen=True)
class BadgeInputs:
    """The facts the badge is built from; every one is recorded with the answer."""

    numbers_traced: bool
    claims_supported: bool | None = None
    intent_aligned: bool | None = None
    flagged_rows: int = 0
    check_caveats: int = 0
    assumptions: int = 0
    lowest_decision_probability: float | None = None
    change_unanswered: bool = False
    follow_up: bool = False
    ranking_single_row: bool = False
    reasons: tuple[str, ...] = field(default_factory=tuple)

    def as_dict(self) -> dict[str, Any]:
        """The inputs as a flat mapping (for ``ConfidenceResult.inputs`` and run records)."""
        return {k: v for k, v in asdict(self).items() if k != "reasons"}


def assign_badge(inputs: BadgeInputs) -> tuple[Badge, list[str]]:
    """The badge and the reasons for it, in the order the rules apply."""
    failed = []
    if not inputs.numbers_traced:
        failed.append("a number is not traced to the result")
    if inputs.claims_supported is False:
        failed.append("a claim is not supported by the result")
    if inputs.intent_aligned is False:
        failed.append("a place or period is outside the plan and the result")
    if inputs.change_unanswered:
        failed.append("the question asks for a change and the answer states none")
    if failed:
        return "not_verified", failed
    caveats = []
    if inputs.flagged_rows:
        caveats.append(f"{inputs.flagged_rows} result rows carry a quality flag")
    if inputs.check_caveats:
        caveats.append(f"{inputs.check_caveats} result checks passed with caveats")
    if inputs.assumptions:
        caveats.append(f"{inputs.assumptions} assumptions or defaults applied")
    if (
        inputs.lowest_decision_probability is not None
        and inputs.lowest_decision_probability < LOW_DECISION_PROBABILITY
    ):
        caveats.append(
            f"a routing decision had probability {inputs.lowest_decision_probability:.2f}"
        )
    if inputs.follow_up:
        caveats.append("a follow-up: the answer depends on reading the earlier turn")
    if inputs.ranking_single_row:
        caveats.append("a ranking answered from one row: the comparison is not shown")
    if caveats:
        return "verified_with_caveats", caveats
    return "verified", ["every check passed; no flagged data, assumption or uncertain decision"]


def flagged_row_count(columns: Sequence[str], rows: Iterable[Sequence[Any]]) -> int:
    """Rows of a result whose ``quality_flag`` is not ``reported``."""
    if "quality_flag" not in columns:
        return 0
    index = list(columns).index("quality_flag")
    return sum(1 for row in rows if row[index] not in (None, "reported"))


def lowest_probability(decisions: Iterable[dict[str, Any]]) -> float | None:
    """The lowest top-label probability among the routing decisions of a run."""
    tops = [
        max(d["probabilities"].values())
        for d in decisions
        if isinstance(d.get("probabilities"), dict) and d["probabilities"]
    ]
    return min(tops) if tops else None


@cache
def badge_table(path: Path = BADGE_TABLE) -> dict[str, Any]:
    """The fitted probability of each badge; empty when the table has not been fitted."""
    if not path.exists():
        return {}
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


def badge_probability(badge: Badge, path: Path = BADGE_TABLE) -> float | None:
    """The development-set success rate of a badge, or None before the table is fitted."""
    value = badge_table(path).get("probability", {}).get(badge)
    return float(value) if value is not None else None


def expected_calibration_error(probabilities: Sequence[float], outcomes: Sequence[bool]) -> float:
    """ECE over the distinct probability values (one bin per badge)."""
    if len(probabilities) != len(outcomes):
        raise ValueError("probabilities and outcomes differ in length")
    if not probabilities:
        return float("nan")
    total = len(probabilities)
    error = 0.0
    for value in set(probabilities):
        members = [o for p, o in zip(probabilities, outcomes, strict=True) if p == value]
        error += len(members) / total * abs(sum(members) / len(members) - value)
    return error
