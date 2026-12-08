"""Milestone 6 place fixes (B1, B3): abbreviations and regions resolved before coverage.

Rules D6c (abbreviations) and D6d (regions) of `data/eval/README.md`, on small tables built in
the test, with the reference files of `configs/reference/`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from analyst.agents.tool_nodes import review_intent
from analyst.contracts import QueryIntent
from analyst.inference.prompts import load_prompt
from analyst.tools.places import resolve_place
from analyst.tools.resolve import resolve_plan
from analyst.tools.sql_runner import ReadOnlyDatabase

STATES = ["Andhra Pradesh", "Karnataka", "Kerala", "Tamil Nadu", "Uttar Pradesh", "Assam"]
STATE = {"dataset_id": "plfs", "dataset_version": "v1", "geo_levels": ["state"]}
MARKET = {"dataset_id": "mandi", "dataset_version": "v1", "geo_levels": ["market"]}
RAIN = {"dataset_id": "rain", "dataset_version": "v1", "geo_levels": ["subdivision"]}
REFS: dict[str, Any] = {
    "imd_subdivisions": pd.DataFrame(
        {
            "subdivision": ["Coastal Karnataka", "North Interior Karnataka", "Kerala"],
            "states": ["Karnataka", "Karnataka", "Kerala"],
        }
    ),
}


def _intent(places: list[str], dataset_id: str = "plfs") -> QueryIntent:
    return QueryIntent.model_validate(
        {
            "action": "answer",
            "dataset_id": dataset_id,
            "indicator_ids": [],
            "place_mentions": places,
            "all_places_level": None,
            "period_mentions": [],
            "categories": {},
            "operation": "ranking",
            "order": "desc",
            "limit": None,
            "derivations": [],
            "changed_slots": [],
            "reason": None,
        }
    )


def _db(tmp_path: Path, name: str, rows: dict[str, list[Any]]) -> ReadOnlyDatabase:
    parquet = tmp_path / f"obs_{name}.parquet"
    pd.DataFrame(rows).to_parquet(parquet)
    return ReadOnlyDatabase({f"obs_{name}": parquet})


def _state_db(tmp_path: Path) -> ReadOnlyDatabase:
    return _db(
        tmp_path,
        "plfs",
        {
            "dataset_version": ["v1"] * len(STATES),
            "geo_level": ["state"] * len(STATES),
            "geo_code": [f"state:{i}" for i in range(len(STATES))],
            "geo_name": STATES,
            "geo_vintage": ["2011"] * len(STATES),
        },
    )


def _plan(places: list[str], db: ReadOnlyDatabase, dataset: dict[str, Any] = STATE) -> Any:
    intent = _intent(places, str(dataset["dataset_id"]))
    return resolve_plan(intent, dataset=dataset, indicators=[], db=db, refs=REFS, catalogue={})


# B3, rule D6c: abbreviations.


def test_an_unambiguous_abbreviation_maps_and_the_mapping_is_stated(tmp_path: Path) -> None:
    plan = _plan(["UP"], _state_db(tmp_path))
    assert [p.name for p in plan.places] == ["Uttar Pradesh"]
    assert not plan.unresolved
    assert any(
        a.code == "ABBREVIATION" and "UP is read as Uttar Pradesh" in a.text
        for a in plan.assumptions
    )


def test_two_abbreviations_in_one_question_map_each(tmp_path: Path) -> None:
    plan = _plan(["TN", "AP"], _state_db(tmp_path))
    assert [p.name for p in plan.places] == ["Tamil Nadu", "Andhra Pradesh"]


def test_an_ambiguous_abbreviation_asks_among_the_states_of_the_table(tmp_path: Path) -> None:
    plan = _plan(["Pradesh"], _state_db(tmp_path))
    assert not plan.places
    [slot] = plan.unresolved
    assert slot.slot == "place"
    assert slot.options == ["Andhra Pradesh", "Uttar Pradesh"]


def test_a_place_matching_nothing_is_not_offered_a_prefix_match(tmp_path: Path) -> None:
    # Rule S3: never the nearest place; M5 offered "Upper Siang or Upper Subansiri" for "UP".
    assert resolve_place("Utt", "plfs", "state", {}, _state_db(tmp_path)).options == []


# B3, rule D6d: regions.


def test_a_fixed_region_expands_to_its_states_and_names_the_missing_ones(tmp_path: Path) -> None:
    plan = _plan(["the five southern States"], _state_db(tmp_path))
    assert [p.name for p in plan.places] == ["Andhra Pradesh", "Karnataka", "Kerala", "Tamil Nadu"]
    assert not plan.unresolved
    note = next(a.text for a in plan.assumptions if a.code == "REGION")
    assert "Five southern States" in note and "no rows for Telangana" in note


def test_the_north_eastern_states_expand_to_the_official_list(tmp_path: Path) -> None:
    plan = _plan(["North Eastern States"], _state_db(tmp_path))
    assert [p.name for p in plan.places] == ["Assam"]
    note = next(a.text for a in plan.assumptions if a.code == "REGION")
    assert "Sikkim" in note and "no rows for" in note


def test_a_region_without_a_fixed_list_asks_with_the_candidate_lists(tmp_path: Path) -> None:
    plan = _plan(["southern states"], _state_db(tmp_path))
    assert not plan.places
    [slot] = plan.unresolved
    assert slot.slot == "place"
    assert "Five southern States" in slot.options and "Southern Zonal Council" in slot.options


def test_a_region_on_the_sub_division_table_uses_the_covering_sub_divisions(
    tmp_path: Path,
) -> None:
    names = list(REFS["imd_subdivisions"]["subdivision"])
    db = _db(
        tmp_path,
        "rain",
        {
            "dataset_version": ["v1"] * len(names),
            "geo_level": ["subdivision"] * len(names),
            "geo_code": [f"subdivision:{i}" for i in range(len(names))],
            "geo_name": names,
            "geo_vintage": ["imd"] * len(names),
        },
    )
    plan = _plan(["five southern States"], db, RAIN)
    assert [p.name for p in plan.places] == names


def test_a_region_on_a_market_table_filters_by_state(tmp_path: Path) -> None:
    db = _db(
        tmp_path,
        "mandi",
        {
            "dataset_version": ["v1"] * 2,
            "geo_level": ["market"] * 2,
            "geo_code": ["market:1", "market:2"],
            "geo_name": ["Guntur", "Kochi"],
            "geo_state": ["Andhra Pradesh", "Kerala"],
            "geo_district": ["Guntur", "Ernakulam"],
            "geo_vintage": ["2024"] * 2,
        },
    )
    plan = _plan(["five southern States"], db, MARKET)
    assert {p.name for p in plan.places} == {"Andhra Pradesh", "Kerala"}


# B1 and B2: the intent step does not decide coverage of a place; a missing slot is asked.

PLFS_TABLE = {"dataset_id": "plfs", "geo_levels": ["state"], "period_types": ["survey_year"]}


def _declined(**changes: Any) -> QueryIntent:
    return _intent(["UP"]).model_copy(update={"action": "decline", "reason": "r", **changes})


def test_a_place_decline_on_a_table_with_the_measure_goes_to_the_resolver() -> None:
    reviewed = review_intent(_declined(missing_slot="place"), PLFS_TABLE, "Unemployment in UP?")
    assert reviewed.action == "answer"
    assert reviewed.missing_slot is None and reviewed.reason is None
    assert reviewed.place_mentions == ["UP"]


def test_a_place_decline_without_a_table_or_a_place_stays_declined() -> None:
    assert review_intent(_declined(missing_slot="place"), None, "q").action == "decline"
    no_place = _declined(missing_slot="place", place_mentions=[])
    assert review_intent(no_place, PLFS_TABLE, "q").action == "decline"


def test_a_missing_measure_stays_a_decline() -> None:
    # Rule E5: counts asked of a rate-only table are declined, not answered with the rate.
    measure = _declined(missing_slot="indicator")
    assert review_intent(measure, PLFS_TABLE, "How many people are unemployed?").action == (
        "decline"
    )


def test_a_missing_group_is_a_clarification() -> None:
    group = _declined(missing_slot="category")
    assert review_intent(group, PLFS_TABLE, "Youth unemployment in UP?").action == "clarify"


def test_the_v2_intent_prompt_loads_and_states_rule_8() -> None:
    root = Path(__file__).resolve().parents[1]
    prompt = load_prompt(root / "configs" / "prompts" / "intent_gepa.v2.md")
    assert (prompt.id, prompt.version) == ("intent_gepa", 2)
    assert "8. Resolve before declining." in prompt.system
    assert "category_mentions" not in prompt.text


def test_the_v3_intent_prompt_puts_the_action_order_first() -> None:
    root = Path(__file__).resolve().parents[1]
    prompt = load_prompt(root / "configs" / "prompts" / "intent_gepa.v3.md")
    assert (prompt.id, prompt.version) == ("intent_gepa", 3)
    rules = prompt.system.split("Rules:", 1)[1]
    assert rules.lstrip().startswith("1. Choose the action in this order.")
    for step in ("a. No listed dataset", "b. A dataset holds", "c. A dataset holds", "e. Whether"):
        assert step in rules
    assert "If the exact measure is not listed" not in prompt.system
    assert "category_mentions" not in prompt.text


def test_a_decline_whose_reason_is_a_place_goes_to_the_resolver() -> None:
    # The model kept the table and declined because the State is not a sub-division (rule D6).
    declined = _declined(
        place_mentions=["Uttar Pradesh"],
        reason="Uttar Pradesh is not a meteorological sub-division in the IMD table.",
    )
    assert review_intent(declined, PLFS_TABLE, "Rain in Uttar Pradesh in July 2012?").action == (
        "answer"
    )


def test_a_decline_whose_reason_is_not_a_place_stays_declined() -> None:
    declined = _declined(place_mentions=["Kerala"], reason="Only the rate is published.")
    assert review_intent(declined, PLFS_TABLE, "How many unemployed in Kerala?").action == (
        "decline"
    )


# Guards from the targeted check after R10 (9 Dec): places the intent step left out.


def _q(
    places: list[str], action: str = "answer", slot: str | None = None, reason: str | None = None
) -> QueryIntent:
    return _intent(places).model_copy(
        update={"action": action, "missing_slot": slot, "reason": reason}
    )


def test_the_state_named_next_to_a_district_qualifies_it() -> None:
    reviewed = review_intent(
        _q(["Aurangabad"]), PLFS_TABLE, "Normal annual rainfall of Aurangabad district in Bihar"
    )
    assert reviewed.place_mentions == ["Aurangabad, Bihar"]


def test_states_asked_about_are_not_used_as_qualifiers() -> None:
    reviewed = review_intent(
        _q(["Kerala", "Tamil Nadu"]), PLFS_TABLE, "Unemployment in Kerala and Tamil Nadu"
    )
    assert reviewed.place_mentions == ["Kerala", "Tamil Nadu"]
    two = review_intent(_q(["Bijapur"]), PLFS_TABLE, "Bijapur, in Karnataka or Chhattisgarh?")
    assert two.place_mentions == ["Bijapur"]  # two States: the resolver asks (rule S2)


def test_a_fixed_region_left_out_by_the_intent_step_is_added() -> None:
    reviewed = review_intent(
        _q([], action="clarify", slot="place", reason="No State given."),
        PLFS_TABLE,
        "Per capita GSDP of the Hindi-speaking States in 2022-23",
    )
    assert reviewed.action == "answer"
    assert reviewed.place_mentions == ["Hindi-speaking States (Region A)"]


def test_a_region_without_a_fixed_list_is_not_added() -> None:
    reviewed = review_intent(_q([]), PLFS_TABLE, "Unemployment in the southern states")
    assert reviewed.place_mentions == []


def test_a_place_clarification_whose_reason_is_the_place_goes_to_the_resolver() -> None:
    asked = _q(
        ["Chandigarh"],
        action="clarify",
        slot="place",
        reason="Chandigarh is not a meteorological sub-division.",
    )
    reviewed = review_intent(asked, PLFS_TABLE, "Chandigarh rainfall, August 2013")
    assert reviewed.action == "answer" and reviewed.missing_slot is None
    other = _q(["Kerala"], action="clarify", slot="place", reason="Which district?")
    assert review_intent(other, PLFS_TABLE, "Kerala district rainfall").action == "clarify"
