#!/usr/bin/python3
from dotenv import load_dotenv, find_dotenv
import os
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

# Конфиденциальные данные
load_dotenv(find_dotenv()) # погрузка .env
API_TOKEN = os.getenv('TG_ADMIN_TOKEN')

# Создание экземпляра бота
bot = Bot(token=API_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(bot, storage=storage)

# Параметры логирования
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    level=logging.INFO)
logger = logging.getLogger(__name__)


# Инициализация пользователя ИЛИ отправка ссылки на выбранный концерт
@dp.message_handler(commands=["start"], state='*')
async def handler(message: types.Message):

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
        for url_event in  urls_photo_dict['2023-03-29'][1]:
            if reference in url_event:
                await message.answer(f"Приобретите билет по ссылке {url_event}") #здесь в  reference должен быть юзернейм, того кто создал ссылку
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
@dp.callback_query_handler()
async def event_callback(callback: types.CallbackQuery):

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



urls_photo_dict = {

    '2023-03-09': [[
                       'https://vladimirkoncert.ru/upload/2023/02/02/PHOTO-2023-02-01-16-36-15%20(2).jpeg.image.resize-350_496_inside_.ba5cab2cd4cee76ffe16ffb43984b706.jpeg',
                       'https://vladimirkoncert.ru/upload/2023/01/12/IMG-20221130-WA0010-1.jpeg.image.resize-350_496_inside_.bc68b51d3c06990eea3093f9e89ba36e.jpeg',
                       'https://vladimirkoncert.ru/upload/2023/01/27/moidodyr%20afisha%20(1)%20(1)%20(2)%20(1).jpeg.image.resize-350_496_inside_.419d2da6e21668d43a2b727556a1bb97.jpeg',],
                   ['https://vladimirkoncert.ru/shows/1828-TANGO-NA-SNEZHNOM-PLYAZHE',
                    'https://vladimirkoncert.ru/shows/1937-PREMERA-DYSHI',
                    'https://vladimirkoncert.ru/shows/1989-MOIDODYR-VOLGOGRADSKII-TEATR-KUKOL',
                    ]],

    '2023-03-29': [[
        'https://www.ivanovokoncert.ru/upload/2022/11/22/gruppa_11.jpeg.image.resize-370_370_inside_.693843dd226a040ffbb471c63a216f8d.jpeg',
        'https://www.ivanovokoncert.ru/upload/2021/09/01/Skazka%20o%20rybake%20i%20rybke.jpeg.image.resize-370_370_inside_.f24265f187356a49605d9a3e484b40d1.jpeg',
        'https://www.ivanovokoncert.ru/upload/2023/02/04/22%20aprelya.png.image.resize-370_370_inside_.86ad5c94d6a5e501216e97fcf733af39.png',
    'https://www.ivanovokoncert.ru/upload/2023/02/09/Mata%20KHari.jpeg.image.resize-370_370_inside_.198cc73430cbbbc050bb9bf3101d5e58.jpeg',],
        ['https://www.ivanovokoncert.ru/shows/439-GRUPPA-PYATERO',
         'https://www.ivanovokoncert.ru/shows/1537-SKAZKA-O-RYBAKE-I-RYBKE',
         'https://www.ivanovokoncert.ru/shows/1997-NA-BOIKOM-MESTE',
         'https://www.ivanovokoncert.ru/shows/2369-MYUZIKL-MATA-KHARI-LYUBOV-I-SHPIONAZH',
         ]],
}


# Возвращаем события на выбранную дату
async def inline_calendar_handler(callback):

    global urls_photo_dict

    task = asyncio.create_task(telegramcalendar.process_calendar_selection(callback, bot))
    selected, date = await task

    # Если дата выбрана, то возвращаем коллаж событий
    if selected:
        await bot.send_message(chat_id=callback.from_user.id,
                        text=messages.calendar_response_message % (date.strftime("%d/%m/%Y")),
                        reply_markup=ReplyKeyboardRemove())
        date = str(date)[:10]
        try:
            media = types.MediaGroup()
            for url_photo, url_website in zip(urls_photo_dict[date][0], urls_photo_dict[date][1]):

                # Получаем Deep_link ссылку на вход в бота ИЗ части ссылки на событие
                start_link = await get_start_link(str(url_website)[-20:], encode=True)
                url_website_html = f''' <i><a href="{start_link}"><b>..........💸КУПИТЬ БИЛЕТ {url_website[-20:]}💸..........</b></a></i> '''

                media.attach_photo(url_photo, url_website_html, parse_mode=ParseMode.HTML)
            await bot.send_media_group(callback.from_user.id, media=media)
        except KeyError:
            await bot.send_message(chat_id=callback.from_user.id,
                                     text='На данную дату нет мероприятий, попробуйте другую.')
        finally:
            await bot.send_message(chat_id=callback.from_user.id,
                                 text='Для приобретения билета нажмите на ссылку под постером "Купить билет" и нажмите СТАРТ')

            await bot.send_message(chat_id=callback.from_user.id,
                                 text=messages.after_photo_event_message)
    return 'Готово!'


if __name__ == '__main__':
    executor.start_polling(dp, skip_updates=True)
