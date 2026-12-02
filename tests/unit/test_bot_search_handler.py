import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from bot.handlers import search


@pytest.mark.parametrize(
    "result",
    [
        [],
        [
            {
                "names": "Рок",
                "dates_day_mon": "02.12",
                "times_events": "19:00",
                "places": "Зал <Сцена>",
                "urls_payments": "https://example.test/tickets",
            }
        ],
    ],
)
def test_search_handler_uses_services_and_returns_html(monkeypatch, result):
    find = Mock(return_value=result)
    log = Mock()
    monkeypatch.setattr(search, "top_closest_meaning_event", find)
    monkeypatch.setattr(search, "log_unique_search", log)
    monkeypatch.setattr(search, "get_platform", Mock(return_value="events_vladimir"))
    monkeypatch.setattr(search.text_normalizer, "normalize_query", lambda text: "рок")
    message = SimpleNamespace(
        text="рок",
        from_user=SimpleNamespace(id=42, username="test"),
        answer=AsyncMock(),
    )
    asyncio.run(search.search_by_text_query(message, None))
    find.assert_called_once_with("рок", search.PLATFORMS_MODELS_DICT["events_vladimir"])
    log.assert_called_once_with(42, "test", "рок", "events_vladimir")
    message.answer.assert_awaited_once()
    response = message.answer.await_args
    assert response.kwargs["parse_mode"] == "HTML"
    if result:
        assert "Зал &lt;Сцена&gt;" in response.args[0]
    else:
        assert response.args[0] == "Подходящих мероприятий не найдено"


def test_failed_search_produces_readable_reply_without_logging_success(monkeypatch):
    monkeypatch.setattr(
        search, "top_closest_meaning_event", Mock(side_effect=RuntimeError("offline"))
    )
    log = Mock()
    monkeypatch.setattr(search, "log_unique_search", log)
    monkeypatch.setattr(search, "get_platform", Mock(return_value="events_vladimir"))
    monkeypatch.setattr(search.text_normalizer, "normalize_query", lambda text: "рок")
    message = SimpleNamespace(
        text="рок", from_user=SimpleNamespace(id=42), answer=AsyncMock()
    )
    asyncio.run(search.search_by_text_query(message, None))
    message.answer.assert_awaited_once_with(
        "Поиск временно недоступен, попробуйте позднее"
    )
    log.assert_not_called()
