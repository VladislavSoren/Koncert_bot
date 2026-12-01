from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from text_ai.search import search_events


def event(name, vector):
    return SimpleNamespace(names=name, api_embeddings=vector, dates_day_mon="01.12", times_events="19:00", places="Зал", urls_payments="https://example.test")


def test_ranks_valid_events_and_preserves_output_contract():
    records = [event("second", [0, 1]), event("missing", None), event("first", [1, 0]), event("zero", [0, 0]), event("wrong", [1, 0, 0]), event("nan", [float("nan"), 0])]
    result = search_events("рок", records, lambda query: [1, 0])
    assert [row["names"] for row in result] == ["first", "second"]
    assert set(result[0]) == {"names", "dates_day_mon", "times_events", "places", "urls_payments"}


@pytest.mark.parametrize("records", [[], [event("none", None)], [event("zero", [0, 0])]])
def test_empty_results_do_not_call_paid_api(records):
    embed = Mock()
    assert search_events("рок", records, embed) == []
    embed.assert_not_called()


def test_empty_query_does_not_call_paid_api():
    embed = Mock()
    assert search_events(" ", [event("one", [1, 0])], embed) == []
    embed.assert_not_called()


def test_limit_and_stable_order():
    assert [row["names"] for row in search_events("рок", [event("a", [1, 0]), event("b", [1, 0])], lambda q: [1, 0], limit=1)] == ["a"]


@pytest.mark.parametrize("vector", [None, [0, 0], [float("inf"), 1]])
def test_invalid_query_vector_is_explicit(vector):
    with pytest.raises(ValueError):
        search_events("рок", [event("a", [1, 0])], lambda q: vector)
