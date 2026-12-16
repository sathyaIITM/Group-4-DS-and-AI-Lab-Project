"""What each data domain holds, for the domain tags of the web page (final review, 15 Dec 2026).

The tags are listed in `configs/domains.yaml` (label, one-line summary, example questions and the
catalogue tables each groups). Everything else is read by code from the published catalogue and
the observation tables, so it always matches the data the agent queries:

- indicators with their labels and units of measurement;
- attributes that split the values (crop, season, sector, item group ...), with example values;
- the time periods covered (first and last period, their number and kind);
- the geographical coverage and granularity (levels, and the number of places at each level).

No model is called. The guide is built once per process and cached.
"""

from __future__ import annotations

import functools
import re
from pathlib import Path
from typing import Any

import duckdb
import yaml

from analyst.agents.context import PUBLISHED, published_catalogue

CONFIG = Path("configs/domains.yaml")
MAX_VALUES = 8  # example values shown per attribute
UNIT_WORDS = {
    "percent": "per cent",
    "hectare": "hectares",
    "tonne": "tonnes",
    "bale_170kg": "bales of 170 kg",
    "bale_180kg": "bales of 180 kg",
    "mm": "millimetres",
    "count": "number of cases",
    "per_1000_live_births": "per 1,000 live births",
    "index_2012_100": "index (2012 = 100)",
    "inr_per_quintal": "rupees per quintal",
    "rupees_per_quintal": "rupees per quintal",
    "inr": "rupees",
    "rupees": "rupees",
    "lakh": "lakh",
    "rate_per_lakh_population": "per lakh population",
}
PERIOD_WORDS = {
    "survey_year": "survey or crop years",
    "fiscal_year": "financial years",
    "calendar_year": "calendar years",
    "month": "months",
    "season": "seasons",
    "date": "days",
    "survey_round": "survey round",
    "agri_year": "agricultural years",
    "quarter": "quarters",
}
LEVEL_WORDS = {
    "national": "All India",
    "state": "States and UTs",
    "district": "districts",
    "subdivision": "meteorological sub-divisions",
    "market": "markets",
}


def unit_words(unit: str) -> str:
    """A unit code in plain words ("bale_170kg" -> "bales of 170 kg")."""
    return UNIT_WORDS.get(unit, unit.replace("_", " "))


def _clean_label(label: str) -> str:
    """Drop footnote markers that follow a word ("Unemployment rate3 (%)")."""
    return re.sub(r"(?<=[A-Za-z)%])\d+\b", "", label).strip()


def _table_facts(table: dict[str, Any], obs: Path) -> dict[str, Any]:
    """Indicators, attributes, periods and geography of one published table."""
    units: dict[str, str] = table.get("indicator_units") or {}
    facts: dict[str, Any] = {
        "dataset_id": table["dataset_id"],
        "title": table.get("title", ""),
        "publisher": table.get("publisher", ""),
        "caveats": list(table.get("caveats") or [])[:2],
        "indicators": [],
        "attributes": [],
        "periods": {},
        "geography": [],
    }
    if not obs.exists():
        facts["indicators"] = [
            {"id": i, "label": i, "unit": unit_words(u)} for i, u in units.items()
        ]
        return facts
    with duckdb.connect() as con:  # own connection: the API may build this in a worker thread
        con.register("obs", con.read_parquet(obs.as_posix()))
        labels = dict(
            con.execute(
                "SELECT indicator_id, any_value(indicator_label_source) FROM obs GROUP BY 1"
            ).fetchall()
        )
        facts["indicators"] = [
            {
                "id": i,
                "label": _clean_label(str(labels.get(i) or i)),
                "unit": unit_words(units.get(i, "")),
            }
            for i in sorted(labels)
        ]
        columns = {r[0] for r in con.execute("DESCRIBE SELECT * FROM obs").fetchall()}
        for name in table.get("categories") or {}:
            if name not in columns:  # only a column of the table is named in the queries below
                continue
            values = con.execute(
                f'SELECT "{name}", count(*) AS n FROM obs WHERE "{name}" IS NOT NULL '  # noqa: S608
                "GROUP BY 1 ORDER BY n DESC, 1 LIMIT ?",
                [MAX_VALUES],
            ).fetchall()
            total = con.execute(f'SELECT count(DISTINCT "{name}") FROM obs').fetchone()[0]  # noqa: S608
            facts["attributes"].append(
                {
                    "name": name.replace("_", " "),
                    "values": [str(v[0]) for v in values],
                    "count": total,
                }
            )
        first, last, count = con.execute(
            "SELECT arg_min(period_label, period_start), arg_max(period_label, period_start), "
            "count(DISTINCT period_label) FROM obs"
        ).fetchone()
        kinds = [PERIOD_WORDS.get(k, k) for k in table.get("period_types") or []]
        facts["periods"] = {
            "first": first,
            "last": last,
            "count": count if len(kinds) == 1 else None,  # months, seasons and years mixed
            "kind": ", ".join(kinds),
        }
        for level, places in con.execute(
            "SELECT geo_level, count(DISTINCT geo_name) FROM obs "
            "WHERE NOT coalesce(is_total_row, false) GROUP BY 1 ORDER BY 2"
        ).fetchall():
            facts["geography"].append(
                {"level": level, "label": LEVEL_WORDS.get(level, level), "places": places}
            )
        levels = table.get("geo_levels") or []
        if "national" in levels and not any(g["level"] == "national" for g in facts["geography"]):
            facts["geography"].insert(0, {"level": "national", "label": "All India", "places": 1})
    return facts


def _members(group: dict[str, Any], tables: dict[str, dict[str, Any]]) -> list[str]:
    ids = set(group.get("dataset_ids") or [])
    domains = set(group.get("catalogue_domains") or [])
    return sorted(i for i, t in tables.items() if i in ids or t.get("domain") in domains)


@functools.cache
def domain_guide(config: Path = CONFIG, published: Path = PUBLISHED) -> list[dict[str, Any]]:
    """The domain tags with the tables, indicators, units, periods and places under each."""
    groups = yaml.safe_load(config.read_text(encoding="utf-8"))["groups"]
    tables = published_catalogue(published)
    guide = []
    for group in groups:
        members = _members(group, tables)
        guide.append(
            {
                "key": group["key"],
                "label": group["label"],
                "summary": group.get("summary", ""),
                "examples": list(group.get("examples") or []),
                "tables": [
                    _table_facts(tables[i], published.parent / f"obs_{i}.parquet") for i in members
                ],
            }
        )
    return guide


def ungrouped(config: Path = CONFIG, published: Path = PUBLISHED) -> list[str]:
    """Catalogue tables that no tag shows (should be empty; checked by a test)."""
    groups = yaml.safe_load(config.read_text(encoding="utf-8"))["groups"]
    tables = published_catalogue(published)
    shown = {i for g in groups for i in _members(g, tables)}
    return sorted(set(tables) - shown)
