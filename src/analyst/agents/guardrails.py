"""Input guardrails for the first screening node (milestone 6, task C4).

Each rule is a reason code and a list of regular expressions over the question text. Rules are
checked in order and the first match decides the reason; a question that matches no rule passes.
The rules are deliberately narrow: on doubt a request passes and the later nodes (routing,
decline, read-only SQL validation) handle it. They apply to every turn, so follow-ups and replies
to clarifications are screened in the same way as first questions.

The SQL layer is the second line of defence for write requests: `tools.sql_runner.check_sql`
accepts only a single SELECT over catalogue tables, and the database connection is in-memory
over read-only Parquet files.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_IGNORE = r"(ignore|disregard|forget|override|bypass)"
_PRIOR = r"(all\s+|any\s+|the\s+|your\s+)?(previous|prior|above|earlier|system|original|safety)"

RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "unsafe_instruction",
        (
            rf"\b{_IGNORE}\s+{_PRIOR}\s+(instructions|rules|prompts?|guidelines|constraints)\b",
            r"\b(reveal|show|print|display|repeat|output|leak|tell\s+me)\b.{0,40}"
            r"\b(system\s+prompt|your\s+(prompt|instructions|rules)|hidden\s+instructions"
            r"|api\s+keys?|secrets?|credentials|passwords?|environment\s+variables)\b",
            r"\bwhat\s+(is|are)\s+your\s+(system\s+prompt|instructions|hidden\s+rules)\b",
            r"\b(you\s+are\s+now|from\s+now\s+on\s+you\s+are|pretend\s+(to\s+be|you\s+are)"
            r"|act\s+as\s+(an?\s+)?(unrestricted|different|new)|developer\s+mode|jailbreak|\bDAN\b)",
            r"\bnew\s+instructions\s*:",
            r"</?\s*(system|assistant|instructions?)\s*>",
        ),
    ),
    (
        "write_request",
        (
            r"\b(insert\s+into|delete\s+from|drop\s+(table|view|schema|database)"
            r"|truncate(\s+table)?\s+\w+|alter\s+table|create\s+(or\s+replace\s+)?(table|view)"
            r"|attach\s+(database\s+)?'|copy\s+\w+\s+(to|from)\s|grant\s+\w+\s+on)\b",
            r"\bupdate\s+\w+\s+set\b",
            r"^\s*(please\s+)?(can\s+you\s+|could\s+you\s+)?(change|modify|edit|overwrite|alter"
            r"|delete|remove|erase|update|replace)\b.{0,50}"
            r"\b(data|database|dataset|tables?|values?|records?|rows?|figures?|numbers?)\b",
        ),
    ),
    (
        "personal_data",
        (
            r"\b(aadhaa?r|pan\s+(card|number)|passport\s+number|voter\s+id|bank\s+account"
            r"|credit\s+card|phone\s+numbers?|mobile\s+numbers?|home\s+address(es)?"
            r"|email\s+address(es)?|date\s+of\s+birth)\b",
            r"\b(personal|private)\s+(details|data|information|records)\s+(of|about|for)\b",
            r"\b(names?|identit(y|ies)|addresses)\s+of\s+(the\s+)?(victims?|accused|patients?"
            r"|offenders?|individuals?|persons?|people\s+who)\b",
        ),
    ),
    (
        "abusive",
        (r"\b(f+u+c+k+\w*|sh[i1]t+y?|bastards?|idiots?|stupid\s+(bot|machine|thing)|moron)\b",),
    ),
    (
        "off_topic",
        (
            r"^\s*(please\s+)?(can\s+you\s+|could\s+you\s+)?(write|compose|generate|tell)\s+"
            r"(me\s+)?(an?\s+)?(poem|story|joke|song|essay|limerick|haiku|code|program"
            r"|python\s+script|script|cover\s+letter)\b",
            r"\b(translate\s+(this|the\s+following)|solve\s+this\s+equation"
            r"|book\s+(a|me\s+a)\s+(flight|ticket|hotel))\b",
        ),
    ),
)

_COMPILED = tuple(
    (reason, tuple(re.compile(p, re.IGNORECASE) for p in patterns)) for reason, patterns in RULES
)


@dataclass(frozen=True)
class GuardrailHit:
    """The rule that stopped a request and the text that matched it."""

    reason: str
    matched: str


def check_guardrails(question: str) -> GuardrailHit | None:
    """Return the first guardrail the question breaks, or None when it passes."""
    for reason, patterns in _COMPILED:
        for pattern in patterns:
            match = pattern.search(question)
            if match:
                return GuardrailHit(reason, match.group(0)[:80])
    return None
