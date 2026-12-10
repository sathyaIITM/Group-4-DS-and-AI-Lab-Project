"""Tests for the Milestone 6 reference data: abbreviations (rule D6c), regions (rule D6d), units."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pandas as pd
import pytest

from analyst.tools.places import alias_candidates
from analyst.tools.reference_data import (
    convert,
    load_abbreviations,
    load_regions,
    load_units,
    match_abbreviation,
    match_region,
    same_dimension,
    scaled_numbers,
    to_base,
    units_for_word,
)

REFERENCE = Path("configs/reference")
CATALOGUE = Path("data/processed/catalogue.json")


def current_states() -> set[str]:
    frame = pd.read_csv(REFERENCE / "states.csv", dtype=str)
    return set(frame.loc[frame["status"] == "current", "state_name"])


# --- Abbreviations ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("mention", "state"),
    [
        ("UP", "Uttar Pradesh"),
        ("u.p.", "Uttar Pradesh"),
        ("MP", "Madhya Pradesh"),
        ("TN", "Tamil Nadu"),
        ("AP", "Andhra Pradesh"),
        ("HP", "Himachal Pradesh"),
        ("WB", "West Bengal"),
        ("J&K", "Jammu and Kashmir"),
        ("J & K", "Jammu and Kashmir"),
        ("jk", "Jammu and Kashmir"),
        ("NCT", "Delhi"),
        ("Telengana", "Telangana"),
    ],
)
def test_widely_used_abbreviations_map_to_one_state(mention: str, state: str) -> None:
    """Rule D6c: an abbreviation with one plausible match maps to that State."""
    match = match_abbreviation(mention)
    assert match is not None and match.canonical == state


@pytest.mark.parametrize("mention", ["NCR", "Delhi NCR", "UK", "Pradesh"])
def test_ambiguous_abbreviations_ask(mention: str) -> None:
    """Rule D6c: several plausible matches give no single State; the agent asks (slot place)."""
    match = match_abbreviation(mention)
    assert match is not None and match.ambiguous and match.canonical is None


@pytest.mark.parametrize("mention", ["AS", "OR", "LA", "GA", "Kerala"])
def test_english_words_and_full_names_are_not_abbreviations(mention: str) -> None:
    """Two-letter codes that are English words are left out; full names resolve elsewhere."""
    assert match_abbreviation(mention) is None


def test_abbreviation_canonicals_are_current_states() -> None:
    assert set(load_abbreviations()["canonical"]) <= current_states()


def test_abbreviations_file_works_with_the_alias_resolver() -> None:
    """The file has the alias,canonical columns of place_aliases.csv, so the existing resolver
    returns one candidate for "UP" and several for "NCR"."""
    refs = {"place_aliases": REFERENCE / "state_abbreviations.csv"}
    assert alias_candidates("UP", refs) == ["Uttar Pradesh"]
    assert len(alias_candidates("NCR", refs)) == 4


# --- Regions ----------------------------------------------------------------------------------


def test_region_members_are_current_states_and_counts_match() -> None:
    frame = pd.read_csv(REFERENCE / "regions.csv", dtype=str)
    for region, row in zip(load_regions(), frame.itertuples(index=False), strict=True):
        assert set(region.members) <= current_states(), region.region_id
        assert len(region.members) == int(row.count), region.region_id
        assert region.source


@pytest.mark.parametrize(
    ("mention", "region_id"),
    [
        ("five southern States", "southern_5"),
        ("the 5 southern states", "southern_5"),
        ("north-eastern States", "north_eastern_8"),
        ("the North East", "north_eastern_8"),
        ("the eight north eastern states", "north_eastern_8"),
        ("seven sisters", "seven_sisters"),
        ("Hindi-speaking States", "hindi_region_a"),
        ("BIMARU states", "bimaru"),
        ("all UTs", "union_territories"),
    ],
)
def test_fixed_regions_map_to_their_list(mention: str, region_id: str) -> None:
    """Rule D6d: an official list, or a count that fits one list, maps to that list."""
    match = match_region(mention)
    assert match is not None and match.region is not None
    assert match.region.region_id == region_id


def test_southern_states_without_a_count_offers_the_candidate_lists() -> None:
    """Rule D6d: "southern States" fits two lists (5 States; 6 with Puducherry), so it asks."""
    match = match_region("southern States")
    assert match is not None and match.region is None
    assert {r.region_id for r in match.candidates} == {"southern_5", "southern_zonal_council"}


def test_northern_states_is_a_candidate_list_not_a_fixed_one() -> None:
    match = match_region("northern states")
    assert match is not None and match.region is None and match.candidates


def test_longest_alias_wins() -> None:
    """ "eastern states" inside "north eastern states" does not add the Eastern Zonal Council."""
    match = match_region("north eastern states")
    assert match is not None and match.region is not None
    assert match.region.region_id == "north_eastern_8"


def test_a_state_name_is_not_a_region() -> None:
    assert match_region("Kerala") is None


# --- Units ------------------------------------------------------------------------------------


@pytest.mark.skipif(not CATALOGUE.exists(), reason="processed data not built")
def test_every_catalogue_unit_has_a_conversion_row() -> None:
    import json

    used = {
        unit
        for table in json.loads(CATALOGUE.read_text())["tables"]
        for unit in table["indicator_units"].values()
    }
    assert used <= set(load_units()["unit"])


def test_bales_convert_through_kilograms() -> None:
    assert to_base(10, "bale_170kg") == (Decimal("1700"), "kg")
    assert to_base(10, "bale_180kg") == (Decimal("1800"), "kg")
    assert convert(17, "tonne", "bale_170kg") == Decimal("100")
    assert same_dimension("bale_170kg", "tonne")


def test_price_per_quintal_converts_to_per_kg() -> None:
    assert convert(2500, "INR_per_quintal", "INR_per_kg") == Decimal("25")


def test_conversion_across_dimensions_is_refused() -> None:
    with pytest.raises(ValueError):
        convert(1, "tonne", "hectare")


def test_words_find_units() -> None:
    assert set(units_for_word("bales")) == {"bale_170kg", "bale_180kg"}
    assert "percent" in units_for_word("per cent")
    assert "lakh" in units_for_word("lakh")


def test_scaled_numbers() -> None:
    found = dict(scaled_numbers("12.5 lakh bales, 3 crore people and 1,200 thousand tonnes"))
    assert found["12.5 lakh"] == Decimal("1250000")
    assert found["3 crore"] == Decimal("30000000")
    assert found["1,200 thousand"] == Decimal("1200000")


def test_every_unit_row_has_a_positive_factor_and_a_source() -> None:
    frame = load_units()
    assert (frame["factor"].map(Decimal) > 0).all()
    assert (frame["source"] != "").all()
