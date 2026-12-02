import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import AsyncMock

from aiogram import Bot, Dispatcher, types
import pytest

from bot.application import create_dispatcher
from bot import routing


TOKEN = "123456:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi"


def message_update(text, *, entities=None):
    return types.Update(
        update_id=1,
        message=types.Message(
            **{
                "message_id": 1,
                "date": 0,
                "chat": {"id": 42, "type": "private"},
                "from": {"id": 42, "is_bot": False, "first_name": "Тест"},
                "text": text,
                "entities": entities or [],
            }
        ),
    )


def set_context(dispatcher):
    Bot.set_current(dispatcher.bot)
    Dispatcher.set_current(dispatcher)


def test_entrypoint_and_handler_imports_need_no_bot_token_or_connections(tmp_path):
    script = """
from unittest.mock import patch
import importlib
import json
import sys
from aiogram import Bot
with patch.object(Bot, "__init__", side_effect=AssertionError("Bot created during import")), patch("psycopg2.connect", side_effect=AssertionError("Database connection")):
    for module in ("music_events_bot", "bot.routing", "bot.handlers.common", "bot.handlers.feedback", "bot.handlers.mailing", "bot.handlers.calendar", "bot.handlers.search"):
        importlib.import_module(module)
assert "yandex_cloud_ml_sdk" not in sys.modules
print(json.dumps({"bot": Bot.get_current() is None}))
"""
    environment = os.environ.copy()
    environment["RESOURCES_INI_PATH"] = str(tmp_path / "missing.ini")
    environment["PYTHONPATH"] = str(Path(__file__).resolve().parents[2])
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=tmp_path,
        env=environment,
        text=True,
        capture_output=True,
        check=True,
        timeout=20,
    )
    assert json.loads(result.stdout) == {"bot": True}
    assert not (tmp_path / "logs").exists()


@pytest.mark.parametrize(
    "text,state,expected",
    [
        ("/start", None, "handler_start"),
        ("Владимир", None, "update_platform"),
        ("Рассылкa_VladislavSoren_тест", None, "make_mailing_test"),
        ("Рассылкa_VladislavSoren", None, "make_mailing"),
        ("Рассылкa_lapca", None, "make_mailing_lapca"),
        ("Перезапустить бота", None, "restart_bot"),
        ("🎁 Донат на развитие", None, "donate_command"),
        ("🍪 Обратная связь", None, "feedback_choice"),
        ("📅 Календарь", None, "get_calendar"),
        ("🔄 Сменить город", None, "change_platform"),
        ("Рок в пятницу", None, "search_by_text_query"),
        ("📍Поставить оценку", "Program_State:feedback", "feedback_branches"),
        ("Рок в пятницу", "Program_State:feedback_review_mark", "review_reg"),
        ("5", "Program_State:feedback_mark", "mark_reg_and_fill_db"),
        ("/start", "Program_State:feedback_review_mark", "handler_start"),
    ],
)
def test_dispatcher_preserves_command_and_state_priorities(
    monkeypatch, text, state, expected
):
    calls = []

    def spy(name):
        async def handler(message, state):
            calls.append(name)

        return handler

    names = (
        "handler_start",
        "update_platform",
        "make_mailing_test",
        "make_mailing",
        "make_mailing_lapca",
        "restart_bot",
        "donate_command",
        "feedback_choice",
        "get_calendar",
        "change_platform",
        "search_by_text_query",
        "feedback_branches",
        "review_reg",
        "mark_reg_and_fill_db",
    )
    for name in names:
        monkeypatch.setattr(routing, name, spy(name))

    async def scenario():
        dispatcher = create_dispatcher(TOKEN)
        set_context(dispatcher)
        try:
            await dispatcher.storage.set_state(chat=42, user=42, state=state)
            entities = (
                [{"type": "bot_command", "offset": 0, "length": 6}]
                if text == "/start"
                else []
            )
            await dispatcher.process_update(message_update(text, entities=entities))
        finally:
            await dispatcher.storage.close()
            await dispatcher.bot.close()

    asyncio.run(scenario())
    assert calls == [expected]


def test_calendar_callback_is_registered_and_dispatched(monkeypatch):
    seen = []

    async def callback_handler(callback, state):
        seen.append(callback.data)

    monkeypatch.setattr(routing, "event_callback", callback_handler)

    async def scenario():
        dispatcher = create_dispatcher(TOKEN)
        set_context(dispatcher)
        try:
            update = types.Update(
                update_id=1,
                callback_query=types.CallbackQuery(
                    **{
                        "id": "calendar-click",
                        "chat_instance": "test",
                        "from": {"id": 42, "is_bot": False, "first_name": "Тест"},
                        "message": message_update("Календарь").message,
                        "data": "CALENDAR;DAY;2026;12;2",
                    }
                ),
            )
            await dispatcher.process_update(update)
        finally:
            await dispatcher.storage.close()
            await dispatcher.bot.close()

    asyncio.run(scenario())
    assert seen == ["CALENDAR;DAY;2026;12;2"]


def test_handlers_use_bot_of_current_dispatcher_instead_of_global_instance():
    async def scenario():
        bots = [Bot(TOKEN), Bot("654321:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi")]
        for bot in bots:
            bot.send_message = AsyncMock()
        try:
            for bot in bots:
                dispatcher = create_dispatcher(bot=bot)
                set_context(dispatcher)
                await dispatcher.process_update(message_update("Донат"))
                await dispatcher.storage.close()
            for bot in bots:
                bot.send_message.assert_awaited_once()
                assert bot.send_message.await_args.args[0] == 42
        finally:
            for bot in bots:
                await bot.close()

    asyncio.run(scenario())


def test_feedback_flow_preserves_state_names_and_database_values(monkeypatch):
    from bot.handlers import feedback
    from bot.states import Program_State

    create_table = []
    records = []
    monkeypatch.setattr(
        feedback, "create_table", lambda *args: create_table.append(args)
    )
    monkeypatch.setattr(feedback, "insert_row", lambda *args: records.append(args))

    async def scenario():
        bot = Bot(TOKEN)
        bot.send_message = AsyncMock()
        dispatcher = create_dispatcher(bot=bot)
        set_context(dispatcher)
        try:
            await asyncio.create_task(
                dispatcher.process_update(message_update("Обратная связь"))
            )
            assert (
                await dispatcher.storage.get_state(chat=42, user=42)
                == Program_State.feedback.state
            )
            await asyncio.create_task(
                dispatcher.process_update(
                    message_update("✏️Оставить отзыв и 📍Поставить оценку")
                )
            )
            assert (
                await dispatcher.storage.get_state(chat=42, user=42)
                == Program_State.feedback_review_mark.state
            )
            await asyncio.create_task(
                dispatcher.process_update(message_update("  Удобный поиск  "))
            )
            assert (
                await dispatcher.storage.get_state(chat=42, user=42)
                == Program_State.feedback_mark.state
            )
            await asyncio.create_task(dispatcher.process_update(message_update("5")))
            assert await dispatcher.storage.get_state(chat=42, user=42) is None
        finally:
            await dispatcher.storage.close()
            await bot.close()

    asyncio.run(scenario())
    assert len(create_table) == 1
    assert records[0][-1][:3] == ("42", "Удобный поиск", "5")
