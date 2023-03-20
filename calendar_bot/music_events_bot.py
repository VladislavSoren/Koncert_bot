#!/usr/bin/python3
from dotenv import load_dotenv, find_dotenv
import os
import logging

from telegram.ext import Updater,CallbackQueryHandler,CommandHandler, CallbackContext
from telegram import  ReplyKeyboardRemove,ParseMode, Update, InputFile

import telegramcalendar
import utils
import messages
import time


# Конфиденциальные данные
load_dotenv(find_dotenv()) # погрузка .env
TOKEN = os.getenv('TG_MUSIC_TOKEN_VLADKONC')

# Информация о каналах
TG_CHANNELS_DICT = {
    'https://t.me/brewers4' : -1001740644213,
    'https://t.me/fogowldev' : -1001857309763,
}
ID_TG_CHANNEL = -1001740644213
NAME_TG_CHANNEL = 'https://t.me/brewers4'

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    level=logging.INFO)

logger = logging.getLogger(__name__)

def start(update, context):
    context.bot.send_message(
        chat_id=update.message.chat_id,
        text=messages.start_message.format(update.message.from_user.first_name),
        parse_mode=ParseMode.HTML)

# A simple command to display the calender
def calendar_handler(update, context):
    update.message.reply_text(text=messages.calendar_message,
                    reply_markup=telegramcalendar.create_calendar())


def inline_handler(update, context):
    query = update.callback_query
    (kind, _, _, _, _) = utils.separate_callback_data(query.data)
    if kind == messages.CALENDAR_CALLBACK:
        inline_calendar_handler(update, context)



urls_photo_dict = {
    '2023-03-08' : [['https://vladimirkoncert.ru/upload/2022/09/22/ZHelannaya.jpeg.image.resize-350_496_inside_.85cd7275bbd60fa79aa605fc5f6f9377.jpeg',
                    'https://vladimirkoncert.ru/upload/2022/12/17/molodezhnoe%20dvizhenie.png.image.resize-350_496_inside_.c66fd966710b955d8517bca7d25857c3.png',
                    'https://vladimirkoncert.ru/upload/2022/12/19/quote-2022-12-18-a64f21f16bd0678323945b9f70e5bc24.jpeg.image.resize-350_496_inside_.ec7c40b3627d2517df0cdc9e564503e8.jpeg',
                    'https://vladimirkoncert.ru/upload/2023/01/18/8%20marta.jpeg.image.resize-350_496_inside_.af3ee02a32749e970a53c7aa12ca226c.jpeg',
                    'https://vladimirkoncert.ru/upload/2023/01/31/A4_Mari_Kraimbreri_2023%20(1).jpeg.image.resize-350_496_inside_.506ad9cf2a1a3db0a4fd9653b2396286.jpeg',
                    'https://vladimirkoncert.ru/upload/2023/02/01/A3_PerFormen_1%20(1).jpeg.image.resize-350_496_inside_.66a95f05129f37ddeb0a2e28f1d29f29.jpeg',
                    'https://vladimirkoncert.ru/upload/2023/02/08/Afisha%20na%20Vladkontsert.jpeg.image.resize-350_496_inside_.4c7fca2c5544012c5f299f4638f0d4b1.jpeg',],
                    ['https://vladimirkoncert.ru/shows/1485-SPEKTAKL-ZHELANNAYA',
                     'https://vladimirkoncert.ru/shows/1786-MOLODEZHNOE-DVIZHENIE',
                     'https://vladimirkoncert.ru/shows/1909-MASTER-KLASS-ZOLOTAYA-KHOKHLOMA',
                     'https://vladimirkoncert.ru/shows/1959-PRAZDNICHNYI-KONTSERT-PERVOE-DYKHANIE-VESNY',
                     'https://vladimirkoncert.ru/shows/1997-Mari-Kraimbreri',
                     'https://vladimirkoncert.ru/shows/1970-Vokalnaya-gruppa-PERFOMEN-s-programmoi-NEZEMNAYA',
                     'https://vladimirkoncert.ru/shows/2019-KONTSERTNAYA-PROGRAMMA-YARCHE-VSEKH-BRILLIANTOV-MIRA',
                     ]],

    '2023-03-08': [[
                       'https://vladimirkoncert.ru/upload/2022/09/22/ZHelannaya.jpeg.image.resize-350_496_inside_.85cd7275bbd60fa79aa605fc5f6f9377.jpeg',
                       'https://vladimirkoncert.ru/upload/2022/12/17/molodezhnoe%20dvizhenie.png.image.resize-350_496_inside_.c66fd966710b955d8517bca7d25857c3.png',
                       'https://vladimirkoncert.ru/upload/2022/12/19/quote-2022-12-18-a64f21f16bd0678323945b9f70e5bc24.jpeg.image.resize-350_496_inside_.ec7c40b3627d2517df0cdc9e564503e8.jpeg',
                       'https://vladimirkoncert.ru/upload/2023/01/18/8%20marta.jpeg.image.resize-350_496_inside_.af3ee02a32749e970a53c7aa12ca226c.jpeg',
                       'https://vladimirkoncert.ru/upload/2023/01/31/A4_Mari_Kraimbreri_2023%20(1).jpeg.image.resize-350_496_inside_.506ad9cf2a1a3db0a4fd9653b2396286.jpeg',
                       'https://vladimirkoncert.ru/upload/2023/02/01/A3_PerFormen_1%20(1).jpeg.image.resize-350_496_inside_.66a95f05129f37ddeb0a2e28f1d29f29.jpeg',
                       'https://vladimirkoncert.ru/upload/2023/02/08/Afisha%20na%20Vladkontsert.jpeg.image.resize-350_496_inside_.4c7fca2c5544012c5f299f4638f0d4b1.jpeg', ],
                   ['https://vladimirkoncert.ru/shows/1485-SPEKTAKL-ZHELANNAYA',
                    'https://vladimirkoncert.ru/shows/1786-MOLODEZHNOE-DVIZHENIE',
                    'https://vladimirkoncert.ru/shows/1909-MASTER-KLASS-ZOLOTAYA-KHOKHLOMA',
                    'https://vladimirkoncert.ru/shows/1959-PRAZDNICHNYI-KONTSERT-PERVOE-DYKHANIE-VESNY',
                    'https://vladimirkoncert.ru/shows/1997-Mari-Kraimbreri',
                    'https://vladimirkoncert.ru/shows/1970-Vokalnaya-gruppa-PERFOMEN-s-programmoi-NEZEMNAYA',
                    'https://vladimirkoncert.ru/shows/2019-KONTSERTNAYA-PROGRAMMA-YARCHE-VSEKH-BRILLIANTOV-MIRA',
                    ]],

    '2023-03-09': [[
                       'https://vladimirkoncert.ru/upload/2023/02/02/PHOTO-2023-02-01-16-36-15%20(2).jpeg.image.resize-350_496_inside_.ba5cab2cd4cee76ffe16ffb43984b706.jpeg',
                       'https://vladimirkoncert.ru/upload/2023/01/12/IMG-20221130-WA0010-1.jpeg.image.resize-350_496_inside_.bc68b51d3c06990eea3093f9e89ba36e.jpeg',
                       'https://vladimirkoncert.ru/upload/2023/01/27/moidodyr%20afisha%20(1)%20(1)%20(2)%20(1).jpeg.image.resize-350_496_inside_.419d2da6e21668d43a2b727556a1bb97.jpeg',],
                   ['https://vladimirkoncert.ru/shows/1828-TANGO-NA-SNEZHNOM-PLYAZHE',
                    'https://vladimirkoncert.ru/shows/1937-PREMERA-DYSHI',
                    'https://vladimirkoncert.ru/shows/1989-MOIDODYR-VOLGOGRADSKII-TEATR-KUKOL',
                    ]],


}

def inline_calendar_handler(update, context):

    global urls_photo_dict

    selected, date = telegramcalendar.process_calendar_selection(update, context)
    if selected:
        context.bot.send_message(chat_id=update.callback_query.from_user.id,
                        text=messages.calendar_response_message % (date.strftime("%d/%m/%Y")),
                        reply_markup=ReplyKeyboardRemove())
        date = str(date)[:10]

        try:
            for url_photo, url_website in zip(urls_photo_dict[date][0], urls_photo_dict[date][1]):
                # Находим нужное фото в базе по дате концерта и отправляем узеру
                context.bot.send_photo(chat_id=update.callback_query.from_user.id,
                                        photo=url_photo,
                                       # caption='''<b>Подробнее</b>. <i>Source</i>: <a href="https://vladimirkoncert.ru/shows/1485-SPEKTAKL-ZHELANNAYA">Pixabay</a>''',
                                       caption=f''' <i><a href="{url_website}">Подробнее</a></i> ''',
                                       parse_mode=ParseMode.HTML)
                time.sleep(2)
        except KeyError:
            context.bot.send_message(chat_id=update.callback_query.from_user.id,
                                     text='На данную дату нет мероприятий, попробуйте другую.')
        finally:
            context.bot.send_message(chat_id=update.callback_query.from_user.id,
                                 text=messages.after_photo_event_message)


if TOKEN == "": print("Please write TOKEN into file")
else:
    updater = Updater(TOKEN,use_context=True)
    dp=updater.dispatcher

    dp.add_handler(CommandHandler("start",start))
    dp.add_handler(CommandHandler("calendar",calendar_handler))
    dp.add_handler(CallbackQueryHandler(inline_handler))

    updater.start_polling()
    updater.idle()
