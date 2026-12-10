"""Milestone 6 fixes for abstention precision (objective O4): a question whether data exists is a
search, a "no table fits" decline on a data question is asked once more, and the run deadline."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from analyst.agents.control_nodes import asks_which_data_exists
from analyst.agents.model_nodes import DECLINE_RECHECK_CALLS, recheck_decline
from analyst.agents.state import Counters


@pytest.mark.parametrize(
    "question",
    [
        "Do you have anything on road accidents?",
        "Do you have any data on infant mortality?",
        "Is there any data on literacy?",
        "Are there statistics on crop yields?",
    ],
)
def test_a_question_whether_data_exists_is_a_search(question: str) -> None:
    assert asks_which_data_exists(question)


@pytest.mark.parametrize(
    "question",
    [
        "Is there data on rainfall in Kerala in 2010?",  # a year: asks for figures
        "What was the unemployment rate in Bihar in 2020-21?",
        "Which State had the most violent crimes?",
        "Unemployment rate in Kerala; do you have it?",  # not at the start
    ],
)
def test_other_questions_are_not(question: str) -> None:
    assert not asks_which_data_exists(question)


def _state(domain: str | None) -> SimpleNamespace:
    return SimpleNamespace(routing=SimpleNamespace(final_domain=domain) if domain else None)


def _intent(action: str = "decline", dataset: str = "none_fit", pointer: str | None = None):
    return SimpleNamespace(action=action, dataset_id=dataset, catalogue_dataset_id=pointer)


LLM = SimpleNamespace(max_llm_calls=8)


def test_a_no_table_decline_on_a_data_question_is_rechecked() -> None:
    assert recheck_decline(_state("rainfall"), _intent(), Counters(llm_calls=1), LLM)


@pytest.mark.parametrize(
    ("state", "intent", "calls"),
    [
        (_state("other"), _intent(), 1),  # not a data question
        (_state(None), _intent(), 1),  # no routing decision
        (_state("rainfall"), _intent(pointer="imd_subdivision_monthly_rainfall"), 1),
        (_state("rainfall"), _intent(action="answer", dataset="imd_x"), 1),
        (_state("rainfall"), _intent(action="clarify", dataset="imd_x"), 1),
        (_state("rainfall"), _intent(), 8 - DECLINE_RECHECK_CALLS + 1),  # budget too low
    ],
)
def test_no_recheck_otherwise(state: SimpleNamespace, intent: SimpleNamespace, calls: int) -> None:
    assert not recheck_decline(state, intent, Counters(llm_calls=calls), LLM)


def test_the_recheck_thinks_more_and_the_deadline_is_75_s() -> None:
    model = yaml.safe_load(Path("configs/model.yaml").read_text(encoding="utf-8"))["hosted_llm"]
    assert model["thinking"]["on_regenerate"]["intent"] == "medium"
    agent = yaml.safe_load(Path("configs/agent.yaml").read_text(encoding="utf-8"))
    assert agent["limits"]["run_deadline_s"] == 75
