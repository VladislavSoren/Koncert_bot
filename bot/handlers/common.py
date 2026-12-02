import asyncio
import logging
import re
from datetime import datetime

from aiogram import types
from aiogram.dispatcher import FSMContext
from aiogram.types import ParseMode
from aiogram.utils.deep_linking import decode_payload

from calendar_bot import messages
from conf.settings import (
    DB_NAME,
    USER,
    PASSWORD,
    HOST,
    PORT,
    IVANOVO,
    VLADIMIR,
    YAR,
    KOSTROMA,
)
from db.models import (
    EventsIvanovo,
    EventsVladimir,
    EventsYar,
    EventsKostroma,
    UsersVladimir,
)
from db.tools import get_platform, get_user_username, insert_row, update_user_platform
from bot.keyboards import change_platform_markup, create_main_menu
from bot.states import stop_states_and_set


def get_user_inf(message):

    inf_list = [
        message.from_user.id,
        message.from_user.first_name,
        message.from_user.username,
        message.chat.id,
        str(message.date),
        VLADIMIR,
        EventsVladimir.__tablename__,
    ]

    # Заполняем список информации о юзере, исключая None и очищая строки от мусора
    inf_list_without_None = []
    for inf_obj in inf_list:
        if inf_obj != None:
            # Если параметр имеет строковый тип, избавляемся от мусора, чтобы всё легло в базу
            if type(inf_obj) == str:
                inf_obj = re.sub(r"[^!?,._:\w\- ]+", "", inf_obj)
                if inf_obj == "":
                    inf_obj = "dirty_nick"
            inf_list_without_None.append(inf_obj)
        else:
            inf_list_without_None.append("None")
    return inf_list_without_None


async def donate_command(message: types.Message, state: FSMContext):
    await message.bot.send_message(
        message.chat.id,
        messages.donate_text,
        reply_markup=create_main_menu(),
        disable_web_page_preview=True,
    )


async def handler_start(message: types.Message, state: FSMContext):

    user_id = message.from_user.id

    async with state.proxy() as user_request_inf:
        # Проверяем, сохранены ли ссылки для перехода к покупке билета
        if "urls_payments_events" in user_request_inf:
            markup = create_main_menu()
            # проверяем нажата ли ссылка юзером
            if message.get_args() != "":
                # Собираем информацию о юзере
                urls_payments_events = user_request_inf["urls_payments_events"]
                names_events = user_request_inf["names_events"]
                dates_year_mon_day = user_request_inf["dates_year_mon_day"]
                username = get_user_username(
                    DB_NAME,
                    UsersVladimir.__tablename__,
                    USER,
                    PASSWORD,
                    HOST,
                    PORT,
                    user_id,
                )

                # Получаем город, если режим 'Ожидаемые', то ставим vladimirkoncert
                current_state = await state.get_state()
                if current_state != "Program_State:expected_mode":
                    platform = get_platform(
                        DB_NAME,
                        UsersVladimir.__tablename__,
                        USER,
                        PASSWORD,
                        HOST,
                        PORT,
                        user_id,
                    )
                else:
                    platform = EventsVladimir.__tablename__

                # Получаем значение стартовой реферальной ссылки на диалог юзера с ботом
                args = message.get_args()

                await message.bot.send_message(
                    message.chat.id, "Нажмите на ссылку ⤵️", reply_markup=markup
                )
                # Декодируем часть ссылки на концерт и ищем соответствие в базе
                reference = decode_payload(args)

                for url_event, name_event, date_year_mon_day in zip(
                    urls_payments_events, names_events, dates_year_mon_day
                ):
                    if reference in url_event:
                        url_website_html = f''' <i><a href="{url_event}"><b>💸Приобретите билет по ссылке💸 </b></a></i> '''
                        await message.answer(
                            url_website_html,
                            parse_mode=ParseMode.HTML,
                            disable_web_page_preview=True,
                        )  # здесь в  reference должен быть юзернейм, того кто создал ссылку
                        logging.info(
                            f"Pay link sent to {username}({user_id}) on {url_event}"
                        )

                        action_time = str(
                            datetime.now().replace(second=0, microsecond=0)
                        )
                        # Заносим действие юзера в БД
                        new_row = [
                            user_id,
                            username,
                            name_event,
                            date_year_mon_day,
                            action_time,
                            platform,
                        ]
                        insert_row(
                            DB_NAME,
                            "users_actions",
                            USER,
                            PASSWORD,
                            HOST,
                            PORT,
                            new_row,
                        )
                        break
                pass
            else:
                await message.bot.send_message(
                    message.chat.id, "Бот перезапущен ✅", reply_markup=markup
                )
        else:
            # Получаем данные для записи юзера и пытаемся занести его в базу
            new_row = get_user_inf(message)
            recorded = insert_row(
                DB_NAME,
                UsersVladimir.__tablename__,
                USER,
                PASSWORD,
                HOST,
                PORT,
                new_row,
            )

            # Если юзер есть в базе, то просто обовнляем меню
            if not recorded:
                markup = create_main_menu()
                await message.bot.send_message(
                    message.chat.id, messages.request_to_action, reply_markup=markup
                )
            else:
                # Если его только занесли, то предлагаем выбрать город
                markup = change_platform_markup()
                await message.bot.send_message(
                    message.chat.id, messages.choose_city, reply_markup=markup
                )


async def update_platform(message, state: FSMContext):

    # Сбрасываем все состояния
    task = asyncio.create_task(stop_states_and_set(state))
    await task

    # Получаем информацию от юзера
    user_id = message.from_user.id
    new_platform = message.text

    await message.bot.send_message(
        chat_id=message.chat.id, text=f'''Выбранный вами город "{new_platform}"📌'''
    )

    markup = create_main_menu()
    await message.bot.send_message(
        message.chat.id, messages.request_to_action, reply_markup=markup
    )

    if new_platform == IVANOVO:
        update_user_platform(
            DB_NAME,
            UsersVladimir.__tablename__,
            USER,
            PASSWORD,
            HOST,
            PORT,
            user_id,
            EventsIvanovo.__tablename__,
        )
    elif new_platform == VLADIMIR:
        update_user_platform(
            DB_NAME,
            UsersVladimir.__tablename__,
            USER,
            PASSWORD,
            HOST,
            PORT,
            user_id,
            EventsVladimir.__tablename__,
        )
    elif new_platform == YAR:
        update_user_platform(
            DB_NAME,
            UsersVladimir.__tablename__,
            USER,
            PASSWORD,
            HOST,
            PORT,
            user_id,
            EventsYar.__tablename__,
        )
    elif new_platform == KOSTROMA:
        update_user_platform(
            DB_NAME,
            UsersVladimir.__tablename__,
            USER,
            PASSWORD,
            HOST,
            PORT,
            user_id,
            EventsKostroma.__tablename__,
        )
    else:
        update_user_platform(
            DB_NAME,
            UsersVladimir.__tablename__,
            USER,
            PASSWORD,
            HOST,
            PORT,
            user_id,
            EventsVladimir.__tablename__,
        )


async def restart_bot(message, state: FSMContext):
    markup = create_main_menu()
    await message.bot.send_message(message.chat.id, "/start", reply_markup=markup)


async def change_platform(message, state: FSMContext):
    markup = change_platform_markup()
    await message.bot.send_message(
        message.chat.id, messages.choose_city, reply_markup=markup
    )
