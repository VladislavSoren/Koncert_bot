#!/usr/bin/python3
from dotenv import load_dotenv, find_dotenv
import os
import datetime
import logging

import telegramcalendar
import utils
import messages

import asyncio

# Импортируем необходимые модули аиограма
from aiogram import Bot, Dispatcher, executor, types
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.types import ParseMode, ReplyKeyboardRemove, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.deep_linking import get_start_link, decode_payload, _create_link

# Функции работы с БД
from DB_functions import *

# Конфиденциальные данные
load_dotenv(find_dotenv()) # погрузка .env
API_TOKEN = os.getenv('TG_ADMIN_TOKEN')
USER = os.getenv('USER')
PASSWORD = os.getenv('PASSWORD')
HOST = os.getenv('HOST')
PORT = os.getenv('PORT')

# Создание экземпляра бота
bot = Bot(token=API_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(bot, storage=storage)

# Параметры логирования
logging.basicConfig(filename="py_log.log",
                    filemode="w",
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    level=logging.INFO)


# Инициализация пользователя ИЛИ отправка ссылки на выбранный концерт
@dp.message_handler(commands=["start"], state='*')
async def handler(message: types.Message, state: FSMContext):

    # Получаем значение стартовой реферальной ссылки на диалог юзера с ботом
    args = message.get_args()

    # Если значение - пустая строка, то отправляем обычное приветствие с календарём
    if args == '':
        await bot.send_message(
            chat_id=message.chat.id,
            text=messages.start_message.format(message.from_user.first_name),
            parse_mode=ParseMode.HTML)
    # Если строка НЕ пустая, то отправляем пользователю ссылку на концерт и регистрируем событие в БД
    else:
        # Декодируем часть ссылки на концерт и ищем соответствие в базе
        reference = decode_payload(args)

        async with state.proxy() as user_request_inf:
            date = user_request_inf['date']

        cols = 'names, urls_images, urls_payments'
        df_events_by_date = get_rows_by_date('koncert_bot', 'events', USER, PASSWORD, HOST, PORT, date, cols)
        urls_payments_events = df_events_by_date['urls_payments'].values
        for url_event in urls_payments_events:
            if reference in url_event:
                await message.answer(f"Приобретите билет по ссылке {url_event}") #здесь в  reference должен быть юзернейм, того кто создал ссылку
                await bot.send_message(chat_id=message.chat.id,
                                       text=messages.after_photo_event_message)
                break


# A simple command to display the calender
@dp.message_handler(commands=['calendar'], state='*')
async def calendar_handler(message, state: FSMContext):

    task = asyncio.create_task(telegramcalendar.create_calendar())

    await bot.send_message(
        chat_id=message.chat.id,
        text=messages.calendar_message,
        reply_markup=await task)


# Ловим нажатие на календарь
@dp.callback_query_handler(state='*')
async def event_callback(callback: types.CallbackQuery, state: FSMContext):

    # Получаем кортэж с информацией выбранной даты вида ['CALENDAR', 'DAY', '2023', '3', '29']
    callback_data_tuple = utils.separate_callback_data(callback.data)
    kind = callback_data_tuple[0]

    # Если нулевой элемент 'CALENDAR'
    if kind == messages.CALENDAR_CALLBACK:
        task = asyncio.create_task(inline_calendar_handler(callback))
        answer = await task
    else:
        await bot.send_message(chat_id=callback.from_user.id,
                               text=callback.data)

    # Когда он перед блоком календаря, то календарь не исполняется
    async with state.proxy() as user_request_inf:
        (_, action, year, month, day) = utils.separate_callback_data(callback.data)
        curr_date = datetime(int(year), int(month), int(day))
        user_request_inf['date'] = str(curr_date)[:10]





# Возвращаем события на выбранную дату
async def inline_calendar_handler(callback):

    task = asyncio.create_task(telegramcalendar.process_calendar_selection(callback, bot))
    selected, date = await task

    # Если дата выбрана, то возвращаем коллаж событий
    if selected:
        await bot.send_message(chat_id=callback.from_user.id,
                        text=messages.calendar_response_message % (date.strftime("%d/%m/%Y")),
                        reply_markup=ReplyKeyboardRemove())
        date = str(date)[:10]
        try:
            cols = 'names, urls_images, urls_payments'
            df_events_by_date = get_rows_by_date('koncert_bot', 'events', USER, PASSWORD, HOST, PORT, date, cols)

            # Если в базе нет информации есть информация о событиях на указанный день
            if len(df_events_by_date) != 0:
                names_events = df_events_by_date['names'].values
                urls_images_events = df_events_by_date['urls_images'].values
                urls_payments_events = df_events_by_date['urls_payments'].values

                media_count = 0
                media = types.MediaGroup()
                for name_event, url_photo, url_website in zip(names_events, urls_images_events, urls_payments_events):

                    # Получаем Deep_link ссылку на вход в бота ИЗ части ссылки на событие
                    start_link = await get_start_link(str(url_website)[-20:], encode=True)
                    url_website_html = f''' <i><a href="{start_link}"><b>💸КУПИТЬ БИЛЕТ💸\n{name_event} </b></a></i> '''

                    media.attach_photo(url_photo, url_website_html, parse_mode=ParseMode.HTML)
                    media_count += 1
                    if media_count == 10:
                        await bot.send_media_group(callback.from_user.id, media=media)
                        media = types.MediaGroup()

                await bot.send_media_group(callback.from_user.id, media=media)
                await bot.send_message(chat_id=callback.from_user.id,
                                       text='Для приобретения билета выберите постер и нажмите на ссылку "Купить билет", затем СТАРТ')
            else:
                await bot.send_message(chat_id=callback.from_user.id,
                                       text='На данную дату нет мероприятий, попробуйте другую.')
        except Exception as e:
            logging.warning(e)
        finally:
            await bot.send_message(chat_id=callback.from_user.id,
                                 text=messages.after_photo_event_message)
    return 'Готово!'


if __name__ == '__main__':
    executor.start_polling(dp, skip_updates=True)
