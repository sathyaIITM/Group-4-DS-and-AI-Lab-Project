"""An LLM judge on the human rating scales, scored against the two human raters.

Milestone 1 (experiment E4) planned an LLM judge, scored against human labels so that the
evaluation is not circular; it was not built for the final report. The judge sees what the raters
saw (the rating sheet row, without the rater's columns) and rates on the same four written scales
(`data/labels/rating_m6/README.md`). It is used as a scorer only when its agreement with each rater
is at least the agreement between the two raters on that scale (`adopt`); it never scores alone.

Agreement: exact agreement and Cohen's kappa (linear weights on the 0-2 scales), as
`scripts/m6_rating.py score` reports for the raters. A length check compares the judge's and the
raters' mean accuracy on the longer and the shorter half of the responses (verbosity bias).
"""

from __future__ import annotations

import json
import statistics
from collections.abc import Mapping, Sequence
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

SCALES: dict[str, Literal["ordinal", "binary"]] = {
    "accuracy_0_2": "ordinal",
    "claims_supported_0_1": "binary",
    "chart_appropriate_0_1": "binary",
    "usefulness_0_2": "ordinal",
}
# The columns a rater fills in; the judge never sees them.
RATER_COLUMNS = (*SCALES, "note")


class JudgeRating(BaseModel):
    """The judge's rating of one row on the four scales of the human rating."""

    model_config = ConfigDict(extra="forbid")

    accuracy_0_2: int = Field(ge=0, le=2)
    claims_supported_0_1: int | None = Field(default=None, ge=0, le=1)
    chart_appropriate_0_1: int | None = Field(default=None, ge=0, le=1)
    usefulness_0_2: int = Field(ge=0, le=2)
    note: str = ""


def judge_input(row: Mapping[str, str]) -> dict[str, str]:
    """The row as the raters saw it: every sheet column except the rating columns."""
    return {k: v for k, v in row.items() if k not in RATER_COLUMNS}


def check_rating(rating: JudgeRating, row: Mapping[str, str]) -> None:
    """Reject a rating that fills a scale the rules leave empty for this row."""
    answered = row.get("outcome") in {"answered", "charted"}
    if not answered and rating.claims_supported_0_1 is not None:
        raise ValueError("claims_supported_0_1 is only for answered rows")
    if not (row.get("result_preview") or "").strip() and rating.chart_appropriate_0_1 is not None:
        raise ValueError("chart_appropriate_0_1 is only for rows with a result")


async def ajudge(row: Mapping[str, str], llm: Any, counters: Any) -> tuple[JudgeRating, Any]:
    """Rate one sheet row with the judge prompt."""
    return await llm.astructured(
        "judge",
        "judge",
        {"row": judge_input(row)},
        JudgeRating,
        counters=counters,
        validate=lambda r: check_rating(r, row),
        node="llm_judge",
    )


def _value(cell: object) -> int | None:
    if cell is None:
        return None
    text = str(cell).strip()
    return int(float(text)) if text else None


def agreement(a: Sequence[int], b: Sequence[int], kind: str) -> dict[str, Any]:
    """Exact agreement and Cohen's kappa of two raters on the rows both rated."""
    from sklearn.metrics import cohen_kappa_score

    exact = sum(x == y for x, y in zip(a, b, strict=True)) / len(a)
    if len(set(a) | set(b)) > 1:
        weights = "linear" if kind == "ordinal" else None
        kappa: float | str = round(float(cohen_kappa_score(a, b, weights=weights)), 3)
    else:
        kappa = "undefined (no variation)"
    return {"rows": len(a), "exact_agreement": round(exact, 3), "kappa": kappa}


def _pairs(
    x: Mapping[str, Mapping[str, Any]], y: Mapping[str, Mapping[str, Any]], scale: str
) -> tuple[list[int], list[int]]:
    keys = [k for k in x if k in y]
    both = [(_value(x[k].get(scale)), _value(y[k].get(scale))) for k in keys]
    kept = [(p, q) for p, q in both if p is not None and q is not None]
    return [p for p, _ in kept], [q for _, q in kept]


def _as_number(kappa: float | str) -> float | None:
    return kappa if isinstance(kappa, float) else None


def compare(
    judge: Mapping[str, Mapping[str, Any]],
    rater_a: Mapping[str, Mapping[str, Any]],
    rater_b: Mapping[str, Mapping[str, Any]],
    sheet: Mapping[str, Mapping[str, str]],
) -> dict[str, Any]:
    """Per scale: judge against each rater, the raters against each other, and the adoption rule.

    The judge is adopted on a scale when its exact agreement with each rater is at least the
    raters' exact agreement and, where the raters' kappa is defined, its kappa with each rater is
    at least theirs."""
    report: dict[str, Any] = {"rows": len(judge), "scales": {}}
    for scale, kind in SCALES.items():
        ab = _pairs(rater_a, rater_b, scale)
        if not ab[0]:
            continue
        humans = agreement(*ab, kind)
        ja, jb = (
            agreement(*_pairs(judge, rater_a, scale), kind),
            agreement(*_pairs(judge, rater_b, scale), kind),
        )
        floor_kappa = _as_number(humans["kappa"])
        adopt = all(j["exact_agreement"] >= humans["exact_agreement"] for j in (ja, jb)) and (
            floor_kappa is None
            or all((_as_number(j["kappa"]) or -1.0) >= floor_kappa for j in (ja, jb))
        )
        judged = [v for k in judge if (v := _value(judge[k].get(scale))) is not None]
        report["scales"][scale] = {
            "judge_vs_A": ja,
            "judge_vs_B": jb,
            "A_vs_B": humans,
            "judge_mean": round(statistics.fmean(judged), 3) if judged else None,
            "adopt": adopt,
        }
    report["length_check"] = length_check(judge, rater_a, rater_b, sheet)
    return report


def length_check(
    judge: Mapping[str, Mapping[str, Any]],
    rater_a: Mapping[str, Mapping[str, Any]],
    rater_b: Mapping[str, Mapping[str, Any]],
    sheet: Mapping[str, Mapping[str, str]],
) -> dict[str, Any]:
    """Mean accuracy of the judge and of the raters on the longer and the shorter half of the
    responses; a judge favouring length rates the longer half higher than the raters do."""
    keys = sorted((k for k in judge if k in sheet), key=lambda k: len(sheet[k].get("answer") or ""))
    half = len(keys) // 2
    groups = {"shorter_half": keys[:half], "longer_half": keys[half:]}

    def mean(source: Mapping[str, Mapping[str, Any]], ids: list[str]) -> float | None:
        values = [
            v
            for k in ids
            if k in source and (v := _value(source[k].get("accuracy_0_2"))) is not None
        ]
        return round(statistics.fmean(values), 3) if values else None

    return {
        name: {"judge": mean(judge, ids), "A": mean(rater_a, ids), "B": mean(rater_b, ids)}
        for name, ids in groups.items()
    }


def read_judged(lines: Sequence[str]) -> dict[str, dict[str, Any]]:
    """Judge ratings keyed by rating id, from the JSON lines the run writes."""
    out: dict[str, dict[str, Any]] = {}
    for line in lines:
        if line.strip():
            record = json.loads(line)
            out[str(record["rating_id"])] = record
    return out
