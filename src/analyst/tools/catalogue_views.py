"""Plain-text views of the catalogue: table descriptions and search listings."""

from __future__ import annotations

import re
from typing import Any

from analyst.data.catalogue import Catalogue, CatalogueTable


def describe_table(catalogue: Catalogue, table_name: str) -> dict[str, Any]:
    """Return a template-ready description from the frozen catalogue."""
    table = catalogue.get(table_name)
    return {
        "name": table.name,
        "status": table.status,
        "domain": table.domain,
        "topic": table.topic,
        "publisher": table.publisher,
        "periods": table.periods,
        "places": table.places,
        "absent_breakdowns": table.absent_breakdowns,
        "lacking_groups": table.lacking_groups,
        "lacking_definitions": table.lacking_definitions,
    }


# Words of the request that name no topic ("Do you have anything on road accidents?"). They
# ranked tables before (22 Dec: rainfall, crime and CPI were listed for road accidents).
_NO_TOPIC = frozenset({
    "a", "an", "the", "do", "does", "did", "you", "your", "we", "i", "me", "my", "is", "are",
    "was", "were", "be", "there", "any", "anything", "something", "on", "about", "of", "for",
    "in", "to", "and", "or", "with", "by", "from", "at", "what", "which", "who", "how", "when",
    "where", "can", "could", "would", "will", "show", "tell", "give", "find", "get", "want",
    "need", "have", "has", "had", "data", "dataset", "datasets", "table", "tables",
    "information", "info", "stats", "statistics", "figure", "figures", "number", "numbers",
    "related", "india", "indian", "please",
})  # fmt: skip


def _topic_words(text: str) -> set[str]:
    """Lower-case words of a text that can name a topic, with a plural "s" taken off."""
    words = re.findall(r"[a-z0-9+]+", text.lower())
    return {
        w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
        for w in words
        if w not in _NO_TOPIC
    }


def search_listing(catalogue: Catalogue, query: str, limit: int = 5) -> list[dict[str, Any]]:
    """Lexically rank catalogue table metadata without inventing coverage. Only words that can
    name a topic count; a request that matches none of them lists no table."""
    tables = catalogue.real_tables()
    asked = _topic_words(query)
    scored = []
    for table in tables:
        doc = f"{table.name.replace('_', ' ')} {table.topic} {table.line} {table.publisher} "
        doc += " ".join(table.describe_questions)
        scored.append((table, len(asked & _topic_words(doc))))
    ranked = sorted(scored, key=lambda pair: pair[1], reverse=True)
    return [
        {
            "name": t.name,
            "topic": t.topic,
            "domain": t.domain,
            "score": float(score),
            "summary": table_summary(t),
        }
        for t, score in ranked[:limit]
        if score > 0
    ]


def table_summary(table: CatalogueTable) -> str:
    """One plain line about a table: what it holds, who publishes it and the periods covered,
    from its catalogue line (no data is read)."""
    what = table.line.split(": ", 1)[-1].strip().rstrip(".")
    if len(what) > 140:
        what = what[:140].rsplit(" ", 1)[0].rstrip(",;") + " ..."
    periods = table.periods
    span = f"{periods[0]} to {periods[-1]}" if len(periods) > 1 else "".join(periods)
    parts = [what[:1].upper() + what[1:], table.publisher]
    stated = bool(periods) and periods[0] in what  # the line already gives the years
    return ". ".join(p for p in parts if p) + (f". Periods: {span}" if span and not stated else "")


def explain(catalogue: Catalogue, table_name: str) -> dict[str, Any]:
    """Explain known catalogue limitations for a table."""
    table: CatalogueTable = catalogue.get(table_name)
    return {
        "name": table.name,
        "available_periods": table.periods,
        "available_places": table.places,
        "missing_breakdowns": table.absent_breakdowns,
        "missing_groups": table.lacking_groups,
        "missing_definitions": table.lacking_definitions,
    }
