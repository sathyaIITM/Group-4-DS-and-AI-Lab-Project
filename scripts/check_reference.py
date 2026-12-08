"""Check the place and unit reference files against the processed tables (Milestone 6, T1 A1-A4).

    python scripts/check_reference.py [--out docs/specs/reference_check.md]

Checks, each reported as pass or fail with the offending rows:

1. Every canonical name in ``state_abbreviations.csv`` and every region member in
   ``regions.csv`` is a current State or UT of ``states.csv``; region counts match.
2. An unambiguous abbreviation has exactly one State; an ambiguous one has two or more rows or
   is marked ambiguous.
3. Every current State and UT maps to at least one IMD sub-division, and every sub-division of
   ``imd_subdivisions.csv`` exists in the rainfall table.
4. ``duplicate_districts.csv`` equals the district names that occur under two or more States in
   each table with a district column (recomputed from the data).
5. Every market alias in ``place_aliases.csv`` whose evidence cites the Mandi feed points at a
   market of the Mandi table.
6. Every unit in ``catalogue.json`` has a row in ``units.csv``.

It also lists, for each State-level table, the members of each region that the table lacks
(the partial-coverage note of rule D6d). Exit status 1 when any check fails.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "configs" / "reference"
PROCESSED = ROOT / "data" / "processed"

DISTRICT_TABLES = {
    "crop_production_district": "geo_name",
    "imd_district_rainfall_normals": "geo_name",
    "nfhs5_district_indicators": "geo_name",
}  # district-level tables; the Mandi table is market-level


def read(name: str) -> pd.DataFrame:
    """Read one reference file as text columns."""
    return pd.read_csv(REFERENCE / name, dtype=str, keep_default_na=False)


def obs(dataset_id: str) -> str:
    """Path of the observation table of a dataset."""
    return str(PROCESSED / f"obs_{dataset_id}.parquet")


def run() -> tuple[list[tuple[str, bool, list[str]]], list[str]]:
    """Run every check; return (name, passed, detail) rows and the region coverage rows."""
    con = duckdb.connect()
    current = set(read("states.csv").query("status == 'current'")["state_name"])
    results: list[tuple[str, bool, list[str]]] = []

    abbreviations = read("state_abbreviations.csv")
    bad = sorted(set(abbreviations["canonical"]) - current)
    results.append(("1a Abbreviations name current States", not bad, bad))
    regions = read("regions.csv")
    problems = []
    for row in regions.itertuples(index=False):
        members = row.members.split(";")
        problems += [f"{row.region_id}: {m}" for m in members if m not in current]
        if len(members) != int(row.count):
            problems.append(f"{row.region_id}: count {row.count} but {len(members)} members")
    results.append(
        ("1b Region members are current States and counts match", not problems, problems)
    )

    problems = []
    for alias, group in abbreviations.groupby("alias"):
        flagged = (group["ambiguous"].str.lower() == "true").any()
        if len(group) > 1 and not flagged:
            problems.append(f"{alias}: several States but not marked ambiguous")
    results.append(
        ("2 Abbreviations: one State each unless marked ambiguous", not problems, problems)
    )

    subdivisions = read("imd_subdivisions.csv")
    mapped = {s for value in subdivisions["states"] for s in value.split(";")}
    in_table = {
        r[0]
        for r in con.execute(
            f"select distinct geo_name from '{obs('imd_subdivision_monthly_rainfall')}'"  # noqa: S608 - fixed path
        ).fetchall()
    }
    problems = [f"State without sub-division: {s}" for s in sorted(current - mapped)]
    problems += [
        f"sub-division not in table: {s}" for s in subdivisions["subdivision"] if s not in in_table
    ]
    results.append(("3 IMD sub-division map complete and in the table", not problems, problems))

    duplicates = read("duplicate_districts.csv")
    problems = []
    for dataset_id, column in DISTRICT_TABLES.items():
        rows = con.execute(
            f"select upper({column}), list(distinct geo_state order by geo_state) "  # noqa: S608 - fixed names
            f"from '{obs(dataset_id)}' where {column} is not null "
            "group by 1 having count(distinct geo_state) > 1"
        ).fetchall()
        found = {(name, state) for name, states in rows for state in states}
        listed = {
            (d.upper(), s)
            for d, s in duplicates.query("dataset_id == @dataset_id")[
                ["district", "state"]
            ].itertuples(index=False)
        }
        problems += [f"{dataset_id}: missing {d}, {s}" for d, s in sorted(found - listed)]
        problems += [f"{dataset_id}: not a duplicate {d}, {s}" for d, s in sorted(listed - found)]
    results.append(("4 Duplicate district names match the data", not problems, problems))

    markets = {
        r[0]
        for r in con.execute(
            f"select distinct geo_name from '{obs('mandi_daily_prices')}'"  # noqa: S608 - fixed path
        ).fetchall()
    }
    aliases = read("place_aliases.csv")
    mandi = aliases[
        aliases["evidence"].str.contains("Mandi feed|market|APMC", case=False)
        & ~aliases["canonical"].isin(current)
    ]
    problems = [
        f"{a} -> {c}"
        for a, c in mandi[["alias", "canonical"]].itertuples(index=False)
        if c not in markets
    ]
    results.append(("5 Market aliases point at Mandi markets", not problems, problems))

    catalogue = json.loads((PROCESSED / "catalogue.json").read_text())["tables"]
    units = set(read("units.csv")["unit"])
    used = {u for table in catalogue for u in table["indicator_units"].values()}
    problems = sorted(used - units)
    results.append(("6 Every catalogue unit has a conversion row", not problems, problems))

    coverage = []
    for table in catalogue:
        if "state" not in table["geo_levels"]:
            continue
        held = {
            r[0]
            for r in con.execute(
                f"select distinct geo_name from '{obs(table['dataset_id'])}' "  # noqa: S608 - catalogue ids
                "where geo_level = 'state'"
            ).fetchall()
        }
        for row in regions.itertuples(index=False):
            lacking = [m for m in row.members.split(";") if m not in held]
            if lacking:
                coverage.append(
                    f"| `{table['dataset_id']}` | {row.region_id} | {', '.join(lacking)} |"
                )
    return results, coverage


def main() -> int:
    """Print the report, optionally write it, and return 1 when a check fails."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=None, help="write a Markdown report here")
    args = parser.parse_args()
    results, coverage = run()
    lines = ["# Reference data check", "", "Generated by `python scripts/check_reference.py`.", ""]
    lines += ["| Check | Result | Detail |", "| --- | --- | --- |"]
    for name, ok, detail in results:
        lines.append(f"| {name} | {'pass' if ok else 'FAIL'} | {'; '.join(detail[:10])} |")
    lines += ["", "## Region members absent from State-level tables", ""]
    lines += ["| Table | Region | Members without State rows |", "| --- | --- | --- |", *coverage]
    report = "\n".join(lines) + "\n"
    if args.out:
        args.out.write_text(report, encoding="utf-8")
    print(report)
    return 0 if all(ok for _, ok, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main())
