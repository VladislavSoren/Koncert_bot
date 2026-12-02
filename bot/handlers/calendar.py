import asyncio
from datetime import datetime

import numpy as np
from aiogram import types
from aiogram.dispatcher import FSMContext
from aiogram.types import ParseMode
from aiogram.utils.deep_linking import get_start_link

from calendar_bot import telegramcalendar, messages, utils
from conf.settings import DB_NAME, USER, PASSWORD, HOST, PORT
from db.models import EventsVladimir, UsersVladimir
from db.tools import get_table, get_row_by_name_and_date, get_platform, get_rows_by_date
from bot.states import stop_states_and_set


def get_names_imgs_pays_lists(table_name):
    names_events = []
    urls_images_events = []
    urls_payments_events = []
    dates_day_mon = []
    times_events = []
    dates_year_mon_day = []

    df_events = get_table(DB_NAME, table_name, USER, PASSWORD, HOST, PORT)

    for name, date_day_mon in zip(
        df_events["names"].values, df_events["dates_day_mon"].values
    ):
        cols = "names, urls_images, urls_payments, dates_day_mon, times_events, dates_year_mon_day"
        name_img_pay = get_row_by_name_and_date(
            DB_NAME,
            EventsVladimir.__tablename__,
            USER,
            PASSWORD,
            HOST,
            PORT,
            cols,
            name,
            date_day_mon,
        )
        if name_img_pay != None:
            names_events.append(name_img_pay[0])
            urls_images_events.append(name_img_pay[1])
            urls_payments_events.append(name_img_pay[2])
            dates_day_mon.append(name_img_pay[3])
            times_events.append(name_img_pay[4])
            dates_year_mon_day.append(name_img_pay[5])

    return (
        names_events,
        urls_images_events,
        urls_payments_events,
        dates_day_mon,
        times_events,
        dates_year_mon_day,
    )


async def get_calendar(message, state: FSMContext):

    # Получаем информацию от юзера
    user_id = message.from_user.id

    # Получаем таблицу событий под выбранную юзером город
    events_table_name = get_platform(
        DB_NAME, UsersVladimir.__tablename__, USER, PASSWORD, HOST, PORT, user_id
    )

    task = asyncio.create_task(telegramcalendar.create_calendar(events_table_name))

    await message.bot.send_message(
        chat_id=message.chat.id, text=messages.calendar_message, reply_markup=await task
    )


async def event_callback(callback: types.CallbackQuery, state: FSMContext):

    # Сбрасываем предыдущее состояние и устанавливаем expected_mode
    task = asyncio.create_task(stop_states_and_set(state, "calendar_mode"))
    await task

    # Получаем кортэж с информацией выбранной даты вида ['CALENDAR', 'DAY', '2023', '3', '29']
    callback_data_tuple = utils.separate_callback_data(callback.data)
    kind = callback_data_tuple[0]

    # Если нулевой элемент 'CALENDAR'
    if kind == messages.CALENDAR_CALLBACK:
        task = asyncio.create_task(inline_calendar_handler(callback))
        urls_payments_events, names_events, dates_year_mon_day = await task

        # Если выбрана дата БЕЗ событий, то словарь сотояний НЕ заполняется
        if urls_payments_events[0] != "None_default":
            async with state.proxy() as user_request_inf:
                user_request_inf["urls_payments_events"] = urls_payments_events
                user_request_inf["names_events"] = names_events
                user_request_inf["dates_year_mon_day"] = dates_year_mon_day

                (_, action, year, month, day) = utils.separate_callback_data(
                    callback.data
                )
                curr_date = datetime(int(year), int(month), int(day))
                user_request_inf["date"] = str(curr_date)[:10]
        else:
            pass
    else:
        await callback.bot.send_message(
            chat_id=callback.from_user.id, text=callback.data
        )


async def post_media_groups(
    callback,
    names_events,
    urls_images_events,
    urls_payments_events,
    times_events,
):

    # Для хранения информации событий БЕЗ фото
    names_events_no_img = []
    times_events_no_img = []
    urls_payments_events_no_img = []

    media_count = 0
    media = types.MediaGroup()
    for name_event, url_photo, url_website, time_event in zip(
        names_events,
        urls_images_events,
        urls_payments_events,
        times_events,
    ):
        # Пропускаем события без названия или ссылки
        if (url_website == "None") or (name_event == "None"):
            continue
        # Пропускаем недоступную ссылку на оплату
        elif url_website == "Bad":
            continue
        # Если НЕТ фото или ссылка на него КРИВАЯ, то добавляем в очередь постинга БЕЗ изображения
        elif (url_photo == "None") or (url_photo == "Bad"):
            names_events_no_img.append(name_event)
            times_events_no_img.append(time_event)
            start_link = await get_start_link(str(url_website)[-20:], encode=True)
            urls_payments_events_no_img.append(start_link)
        # Если же ркивоты не обнаружено, то добавляем событие в медиагруппу
        else:
            # Получаем Deep_link ссылку на вход в бота ИЗ части ссылки на событие
            start_link = await get_start_link(str(url_website)[-20:], encode=True)
            url_website_html = f''' <i><a href="{start_link}"><b>💸КУПИТЬ БИЛЕТ💸\n{name_event} </b></a></i> '''

            # Добаляем событие в медиа группу
            media.attach_photo(url_photo, url_website_html, parse_mode=ParseMode.HTML)
            media_count += 1

            # Если событий в медиагруппе набирается 10, то отправляем её (ограничение API телгерамма)
            if media_count == 10:
                await callback.bot.send_media_group(callback.from_user.id, media=media)
                media = types.MediaGroup()
                media_count = 0

    if len(media.media) != 0:
        await callback.bot.send_media_group(callback.from_user.id, media=media)
    await callback.bot.send_message(
        chat_id=callback.from_user.id,
        text='Для приобретения билета выберите постер и нажмите на ссылку "Купить билет"🎫',
    )

    # Формируем сообщения для событий без постеров
    text_inf = ""
    count = 1
    for name_event, time_event, url_website in zip(
        names_events_no_img,
        times_events_no_img,
        urls_payments_events_no_img,
    ):
        text_inf = (
            text_inf
            + f'''{count}. <b>{name_event}</b>\nВремя: <i>{time_event}</i>\n<a href="{url_website}">💸КУПИТЬ БИЛЕТ💸</a>\n\n'''
        )
        count += 1

    # И если такие были, т.е. текст наполнился, то отправляем сообщение
    if text_inf != "":
        await callback.bot.send_message(
            chat_id=callback.from_user.id,
            text=text_inf,
            disable_web_page_preview=True,
            parse_mode=ParseMode.HTML,
        )

    return "Ready!"


async def inline_calendar_handler(callback):

    # Получаем информацию от юзера
    user_id = callback.from_user.id

    # По умолчанию возвращаемые значения равные нампи массиву с элементом None_default
    urls_payments_events = np.array(["None_default"])
    names_events = np.array(["None_default"])
    dates_year_mon_day = np.array(["None_default"])

    # Получаем название таблицы событий под выбранную юзером город
    events_table_name = get_platform(
        DB_NAME, UsersVladimir.__tablename__, USER, PASSWORD, HOST, PORT, user_id
    )

    task = asyncio.create_task(
        telegramcalendar.process_calendar_selection(
            callback, callback.bot, events_table_name
        )
    )
    selected, date = await task

    # Если дата выбрана, то возвращаем коллаж событий
    if selected:
        await callback.bot.send_message(
            chat_id=user_id,
            text=messages.calendar_response_message % (date.strftime("%d/%m/%Y")),
        )
        date = str(date)[:10]

        # Получаем информацию о событиях на выбранную дату
        cols = "names, urls_images, urls_payments, times_events, dates_year_mon_day"
        df_events_by_date = get_rows_by_date(
            DB_NAME, events_table_name, USER, PASSWORD, HOST, PORT, date, cols
        )

        # Если в базе есть информация о событиях на указанный день
        if len(df_events_by_date) != 0:
            names_events = df_events_by_date["names"].values
            urls_images_events = df_events_by_date["urls_images"].values
            urls_payments_events = df_events_by_date["urls_payments"].values
            times_events = df_events_by_date["times_events"].values
            dates_year_mon_day = df_events_by_date["dates_year_mon_day"].values

            # Отправляем медиагруппы
            task = asyncio.create_task(
                post_media_groups(
                    callback,
                    names_events,
                    urls_images_events,
                    urls_payments_events,
                    times_events,
                )
            )
            await task
        else:
            await callback.bot.send_message(
                chat_id=callback.from_user.id,
                text="На данную дату нет мероприятий, попробуйте другую.",
            )

    return urls_payments_events, names_events, dates_year_mon_day
