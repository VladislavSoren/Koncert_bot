#!/usr/bin/env python3
#
# A library that allows to create an inline calendar keyboard.
# grcanosa https://github.com/grcanosa
#
"""
Base methods for calendar keyboard creation and processing.
"""


#from telegram import InlineKeyboardButton, InlineKeyboardMarkup,ReplyKeyboardRemove
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardRemove
from dotenv import load_dotenv, find_dotenv
import asyncio
import os
import calendar
import messages
import utils
from DB_functions import *
import datetime

# Конфиденциальные данные
load_dotenv(find_dotenv()) # погрузка .env
USER = os.getenv('USER')
PASSWORD = os.getenv('PASSWORD')
HOST = os.getenv('HOST')
PORT = os.getenv('PORT')


def create_callback_data(action, year, month, day):
    """ Create the callback data associated to each button"""
    return messages.CALENDAR_CALLBACK + ";" + ";".join([action, str(year), str(month), str(day)])


def get_date_without_time(now_date_y_m_d):
    now_date_y_m_d = str(now_date_y_m_d)[:10]
    now_date_y_m_d = datetime.datetime.strptime(now_date_y_m_d, '%Y-%m-%d')
    return now_date_y_m_d


async def create_calendar(events_table_name, year=None,month=None):
    """
    Create an inline keyboard with the provided year and month
    :param int year: Year to use in the calendar, if None the current year is used.
    :param int month: Month to use in the calendar, if None the current month is used.
    :return: Returns the InlineKeyboardMarkup object with the calendar.
    """
    now = datetime.datetime.now()
    if year == None: year = now.year
    if month == None: month = now.month
    now_date_y_m_d = datetime.datetime.now()
    now_date_y_m_d = get_date_without_time(now_date_y_m_d)
    curr_year_month = str(datetime.datetime(int(year), int(month), 1))[:7]
    data_ignore = create_callback_data("IGNORE", year, month, 0)

    Markup = InlineKeyboardMarkup(row_width=7, )

    #First row - Month and Year
    Markup.row(InlineKeyboardButton(calendar.month_name[month]+" "+str(year),callback_data=data_ignore))

    # Получаем дни с событиями в текущем месяце
    dates_with_events = get_dates_with_events('koncert_bot', events_table_name, USER, PASSWORD, HOST, PORT, 'dates_year_mon_day',
                                              curr_year_month)
    dates_with_events = set(dates_with_events)

    # Формируем список дней с учётом того, что НЕ актуальные НЕ берём
    days_events = []
    for date_event in dates_with_events:
        date_event = get_date_without_time(date_event)
        if date_event >= now_date_y_m_d:
            days_events.append(date_event.day)

    #Second row - Week Days
    row=[]
    for day in ["ПН", "ВТ", "СР", "ЧТ", "ПТ", "СБ", "ВС"]:
        row.append(InlineKeyboardButton(day, callback_data=data_ignore))
    Markup.add(*row)

    my_calendar = calendar.monthcalendar(year, month)
    for week in my_calendar:
        row=[]
        for day in week:
            if(day==0):
                row.append(InlineKeyboardButton(" ", callback_data=data_ignore))
            else:
                if day in days_events:
                    row.append(InlineKeyboardButton(f'{day}🎸', callback_data=create_callback_data("DAY",year,month,day)))
                else:
                    row.append(InlineKeyboardButton(day, callback_data=create_callback_data("DAY",year,month,day)))
        Markup.add(*row)

    #Last row - Buttons
    row=[]
    row.append(InlineKeyboardButton("<", callback_data=create_callback_data("PREV-MONTH",year,month,day)))
    row.append(InlineKeyboardButton(" ", callback_data=data_ignore))
    row.append(InlineKeyboardButton(">", callback_data=create_callback_data("NEXT-MONTH",year,month,day)))
    Markup.add(*row)

    return Markup


# Функция обновления календаря
async def process_calendar_selection(callback, bot, events_table_name):
    """
    Process the callback_query. This method generates a new calendar if forward or
    backward is pressed. This method should be called inside a CallbackQueryHandler.
    :param telegram.Bot bot: The bot, as provided by the CallbackQueryHandler
    :param telegram.Update update: The update, as provided by the CallbackQueryHandler
    :return: Returns a tuple (Boolean,datetime.datetime), indicating if a date is selected
                and returning the date if so.
    """

    ret_data = (False, None)
    query = callback
    # print(query)
    (_,action,year,month,day) = utils.separate_callback_data(query.data)
    curr = datetime.datetime(int(year), int(month), 1)

    if action == "IGNORE":
        await bot.answer_callback_query(callback_query_id=query.id)
    elif action == "DAY":
        await bot.edit_message_text(text=query.message.text,
            chat_id=query.message.chat.id,
            message_id=query.message.message_id
            )
        ret_data = True, datetime.datetime(int(year), int(month), int(day))
    elif action == "PREV-MONTH":
        pre = curr - datetime.timedelta(days=1)

        # Создаём задачу по созданию календаря
        task_create_calendar = asyncio.create_task(create_calendar(events_table_name, int(pre.year),int(pre.month)))

        await bot.edit_message_text(text=query.message.text,
            chat_id=query.message.chat.id,
            message_id=query.message.message_id,
            reply_markup=await task_create_calendar)

    elif action == "NEXT-MONTH":
        ne = curr + datetime.timedelta(days=31)

        # Создаём задачу по созданию календаря
        task_create_calendar = asyncio.create_task(create_calendar(events_table_name, int(ne.year),int(ne.month)))

        await bot.edit_message_text(text=query.message.text,
            chat_id=query.message.chat.id,
            message_id=query.message.message_id,
            reply_markup=await task_create_calendar)
    else:
        await bot.answer_callback_query(callback_query_id= query.id,text="Something went wrong!")
        # UNKNOWN
    return ret_data
