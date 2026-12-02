#!/usr/bin/python3
"""Создание и запуск приложения без сетевых действий при импорте."""

import logging
from pathlib import Path

from aiogram import Bot, Dispatcher, executor
from aiogram.contrib.fsm_storage.memory import MemoryStorage


def create_dispatcher(
    token: str | None = None, *, bot=None, storage=None
) -> Dispatcher:
    """Собрать обработчики, не подключаясь к Telegram, БД или облачной модели."""
    from bot.routing import setup_handlers

    if bot is None:
        if token is None:
            from conf.settings import API_TOKEN

            token = API_TOKEN
        bot = Bot(token=token, timeout=30)
    if storage is None:
        storage = MemoryStorage()
    dispatcher = Dispatcher(bot, storage=storage)
    setup_handlers(dispatcher)
    return dispatcher


def initialize_search():
    from bot.platforms import PLATFORMS_MODELS_DICT
    from text_ai.tools import initialize_service

    for model in PLATFORMS_MODELS_DICT.values():
        initialize_service(model)


def main():
    Path("logs").mkdir(exist_ok=True)
    logging.basicConfig(
        filename="./logs/main_app.log",
        filemode="w",
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=logging.INFO,
    )
    dispatcher = create_dispatcher()
    initialize_search()
    logging.info("Start polling")
    executor.start_polling(dispatcher, skip_updates=True)
    logging.info("Finish polling")


if __name__ == "__main__":
    main()
