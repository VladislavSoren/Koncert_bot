"""Регистрация обработчиков: приоритетные сценарии идут перед общим поиском."""

from aiogram import types

from conf.settings import IVANOVO, VLADIMIR, YAR, KOSTROMA
from bot.states import Program_State
from bot.handlers.common import (
    handler_start,
    donate_command,
    update_platform,
    restart_bot,
    change_platform,
)
from bot.handlers.feedback import (
    feedback_choice,
    feedback_branches,
    review_reg,
    mark_reg_and_fill_db,
)
from bot.handlers.mailing import make_mailing_test, make_mailing, make_mailing_lapca
from bot.handlers.calendar import get_calendar, event_callback
from bot.handlers.search import search_by_text_query


def setup_handlers(dp):
    """
    Регистрация всех хендлеров в правильном порядке
    Порядок ВАЖЕН: от самых специфичных к самым общим
    """

    # 1. КОМАНДЫ (commands= имеют высокий приоритет)
    dp.register_message_handler(handler_start, commands=["start"], state="*")

    # 2. КОНКРЕТНЫЕ СОСТОЯНИЯ FSM (имеют высший приоритет для своего состояния)
    # Обратная связь - выбор действия
    dp.register_message_handler(
        feedback_branches,
        lambda message: (
            message.text
            in ("✏️Оставить отзыв и 📍Поставить оценку", "📍Поставить оценку")
        ),
        state=Program_State.feedback,
    )

    # Обратная связь - отзыв
    dp.register_message_handler(review_reg, state=Program_State.feedback_review_mark)

    # Обратная связь - оценка
    dp.register_message_handler(mark_reg_and_fill_db, state=Program_State.feedback_mark)

    # 3. СПЕЦИФИЧНЫЕ ТЕКСТОВЫЕ СООБЩЕНИЯ С state='*'
    # Выбор города (точное совпадение)
    dp.register_message_handler(
        update_platform,
        lambda message: message.text in (IVANOVO, VLADIMIR, YAR, KOSTROMA),
        state="*",
    )

    # Рассылка тест (точное совпадение)
    dp.register_message_handler(
        make_mailing_test,
        lambda message: message.text == "Рассылкa_VladislavSoren_тест",
        state="*",
    )

    # Рассылка основная (точное совпадение)
    dp.register_message_handler(
        make_mailing,
        lambda message: message.text == "Рассылкa_VladislavSoren",
        state="*",
    )

    dp.register_message_handler(
        make_mailing_lapca, lambda message: message.text == "Рассылкa_lapca", state="*"
    )

    # Перезапустить бота (точное совпадение)
    dp.register_message_handler(
        restart_bot, lambda message: message.text == "Перезапустить бота", state="*"
    )

    # 4. ТЕКСТ С КЛЮЧЕВЫМИ СЛОВАМИ С state='*'
    # Донат - должен быть ДО search_by_text_query
    dp.register_message_handler(
        donate_command,
        lambda message: "донат" in message.text.lower(),
        state="*",  # ловим в ЛЮБОМ состоянии
    )

    # Обратная связь (ключевое слово)
    dp.register_message_handler(
        feedback_choice,
        lambda message: "обратная связь" in message.text.lower(),
        state="*",
    )

    # Календарь (ключевое слово)
    dp.register_message_handler(
        get_calendar, lambda message: "календарь" in message.text.lower(), state="*"
    )

    # Сменить город (ключевое слово)
    dp.register_message_handler(
        change_platform,
        lambda message: "сменить город" in message.text.lower(),
        state="*",
    )

    # 5. САМЫЙ ОБЩИЙ ХЕНДЛЕР - поиск по тексту
    # Регистрируется ПОСЛЕ ВСЕХ специфичных хендлеров
    dp.register_message_handler(
        search_by_text_query,
        state="*",
        content_types=types.ContentTypes.TEXT,  # только текстовые сообщения
    )

    # 6. CALLBACK ХЕНДЛЕР (отдельный тип)
    dp.register_callback_query_handler(event_callback, state="*")
