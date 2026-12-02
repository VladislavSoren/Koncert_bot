import asyncio
import logging
from datetime import datetime

from aiogram import types
from aiogram.dispatcher import FSMContext

from conf.settings import DB_NAME, USER, PASSWORD, HOST, PORT
from db.models import UsersVladimir
from db.tools import get_platform, insert_row
from text_ai.tools import text_normalizer, top_closest_meaning_event
from utils.cache import cache_result
from bot.formatting import format_search_results
from bot.keyboards import create_main_menu
from bot.platforms import PLATFORMS_MODELS_DICT


@cache_result(ttl=600)
def log_unique_search(user_id, username, query, platform):
    action_time = str(datetime.now().replace(second=0, microsecond=0))
    new_row = [user_id, username, query, "None", action_time, platform]
    insert_row(DB_NAME, "users_actions", USER, PASSWORD, HOST, PORT, new_row)


async def search_by_text_query(message: types.Message, state: FSMContext):
    response = "Пожалуйста введите более подробное описание 🤔"

    query = text_normalizer.normalize_query(message.text)

    if query and len(query) > 2:
        user_id = message.from_user.id
        table_name = get_platform(
            DB_NAME, UsersVladimir.__tablename__, USER, PASSWORD, HOST, PORT, user_id
        )
        model = PLATFORMS_MODELS_DICT[table_name]

        try:
            top_events = await asyncio.to_thread(
                top_closest_meaning_event, query, model
            )
        except Exception:
            logging.exception("Ошибка семантического поиска")
            await message.answer("Поиск временно недоступен, попробуйте позднее")
            return
        await asyncio.to_thread(
            log_unique_search,
            user_id,
            message.from_user.username,
            query,
            model.__tablename__,
        )

        response = format_search_results(
            top_events, clean_place=text_normalizer.clean_place_text
        )

    # Отображаем виджеты
    markup = create_main_menu()
    await message.answer(
        response,
        reply_markup=markup,
        parse_mode="HTML",
        disable_web_page_preview=True,
    )
