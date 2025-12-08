#!/usr/bin/python3

import calendar_bot.telegramcalendar as telegramcalendar
import calendar_bot.utils as utils
import calendar_bot.messages as messages
import re

import asyncio

# Импортируем необходимые модули аиограма
from aiogram import Bot, Dispatcher, executor, types
from aiogram.dispatcher import FSMContext
from aiogram.dispatcher.filters.state import State, StatesGroup
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.types import ParseMode
from aiogram.utils.deep_linking import get_start_link, decode_payload

# Конфиденциальные данные
from conf.settings import API_TOKEN, DB_NAME, USER, PASSWORD, HOST, PORT

# Функции работы с БД
from db.tools import *
from datetime import datetime
from tools.users_for_test import my_accounts, others_accounts
from text_ai.tools import text_normalizer, top_closest_meaning_event

import logging


# Параметры логирования
logging.basicConfig(filename="py_log.log",
                    filemode="w",
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    level=logging.INFO)

logging.warning(f"Finish logging config")

expected_events = 'expected_events_vladimir'
afish_events = 'afish_events_vladimir'

class Program_State(StatesGroup):
    expected_mode = State()  # Режим обратной связи
    afish_mode = State()
    calendar_mode = State()
    feedback = State()  # Режим обратной связи (общий)
    feedback_review_mark = State() # Режим фиксации отзыва
    feedback_mark = State()  # Режим фиксации оценки


# Создание экземпляра бота
bot = Bot(token=API_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(bot, storage=storage)

logging.warning(f"Finish config of bot")

def create_main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    item0 = types.KeyboardButton("🔄 Сменить платформу", )
    item1 = types.KeyboardButton("❤️ Самые ожидаемые концерты", )
    item2 = types.KeyboardButton("📅 Календарь", )
    item3 = types.KeyboardButton("🍪 Обратная связь", )
    item4 = types.KeyboardButton("🎁 Донат на развитие", )

    markup.add(item0)
    markup.add(item1)
    markup.add(item2)
    markup.add(item3, item4)

    return markup


def change_town_markup():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    # item1 = types.KeyboardButton("Иваново", )
    item2 = types.KeyboardButton("Владимир")
    # item3 = types.KeyboardButton("Кострома", )
    # item4 = types.KeyboardButton("Ярославль")
    markup.add('Мой город:')
    # markup.add(item1, item2)
    # markup.add(item3, item4)
    markup.add(item2)
    return markup

def change_platform_markup():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    item1 = types.KeyboardButton("Владимир Концерт")
    item2 = types.KeyboardButton("Бар ЦЕХ")
    item3 = types.KeyboardButton("Центр Классической Музыки")
    markup.add(item1)
    markup.add(item2)
    markup.add(item3)

    return markup


# Функция получения информации об ожидаемых или афишных мероприятиях
def get_names_imgs_pays_lists(table_name):
    names_events = []
    urls_images_events = []
    urls_payments_events = []
    dates_day_mon = []
    times_events = []
    dates_year_mon_day = []

    df_events = get_table(DB_NAME, table_name, USER, PASSWORD, HOST, PORT)

    for name, date_day_mon in zip(df_events['names'].values, df_events['dates_day_mon'].values):
        cols = 'names, urls_images, urls_payments, dates_day_mon, times_events, dates_year_mon_day'
        name_img_pay = get_row_by_name_and_date(DB_NAME, 'events_vladimir', USER, PASSWORD, HOST, PORT, cols,  name, date_day_mon)
        if name_img_pay != None:
            names_events.append(name_img_pay[0])
            urls_images_events.append(name_img_pay[1])
            urls_payments_events.append(name_img_pay[2])
            dates_day_mon.append(name_img_pay[3])
            times_events.append(name_img_pay[4])
            dates_year_mon_day.append(name_img_pay[5])

    return names_events, urls_images_events, urls_payments_events, dates_day_mon, times_events, dates_year_mon_day


# Функция получения данных о юзере и их предобработка перед занесением в базу
def get_user_inf(message):

    inf_list = [
        message.from_user.id,
        message.from_user.first_name,
        message.from_user.username,
        message.chat.id,
        str(message.date),
        'Владимир',
        'vladimirkoncert'
    ]

    # Заполняем список информации о юзере, исключая None и очищая строки от мусора
    inf_list_without_None = []
    for inf_obj in inf_list:
        if inf_obj != None:
            # Если параметр имеет строковый тип, избавляемся от мусора, чтобы всё легло в базу
            if type(inf_obj) == str:
                inf_obj = re.sub(r'[^!?,._:\w\- ]+', '', inf_obj)
                if inf_obj == '':
                    inf_obj = 'dirty_nick'
            inf_list_without_None.append(inf_obj)
        else:
            inf_list_without_None.append('None')
    return inf_list_without_None


# Функция получения названия таблицы с событием по имени платформы
def get_events_table_for_platform(users_table, USER, PASSWORD, HOST, PORT, user_id):
    platform = get_platform(DB_NAME, users_table, USER, PASSWORD, HOST, PORT, user_id)
    if platform == 'vladimirkoncert':
        events_table = 'events_vladimir'
    elif platform == 'bar_zeh':
        events_table = 'events_bar_zeh'
    elif platform == 'ccm':
        events_table = 'events_ccm'
    return events_table


async def stop_states_and_set(state: FSMContext, name_state_to_set='No'):
    # Збрасывает все состояния
    await state.reset_state()
    await state.finish()

    if name_state_to_set == 'expected_mode':
        await Program_State.expected_mode.set()
    if name_state_to_set == 'afish_mode':
        await Program_State.afish_mode.set()
    if name_state_to_set == 'calendar_mode':
        await Program_State.calendar_mode.set()
    if name_state_to_set == 'feedback':
        await Program_State.feedback.set()
    if name_state_to_set == 'feedback_review_mark':
        await Program_State.feedback_review_mark.set()
    if name_state_to_set == 'feedback_mark':
        await Program_State.feedback_mark.set()

    return 'Ready'


@dp.message_handler(lambda message: "донат" in message.text.lower())
async def donate_command(message: types.Message):
    await bot.send_message(message.chat.id, messages.donate_text, reply_markup=create_main_menu(), disable_web_page_preview=True)


# Инициализация пользователя ИЛИ отправка ссылки на выбранный концерт
@dp.message_handler(commands=["start"], state='*')
async def handler_start(message: types.Message, state: FSMContext):

    # Получаем ID юзера
    user_id = message.from_user.id

    async with state.proxy() as user_request_inf:

        # Проверяем были ли получены deep_links на покупкуuser_request_inf = {FSMContextProxy: 4} <aiogram.dispatcher.storage.FSMContextProxy object at 0x7f0a70345240> билета (юзер нажал start с целью покупки)
        if 'urls_payments_events' in user_request_inf:
            markup = create_main_menu()
            # проверяем нажата ли ссылка юзером
            if message.get_args() != '':
                # Собираем информацию о юзере
                urls_payments_events = user_request_inf['urls_payments_events']
                names_events = user_request_inf['names_events']
                dates_year_mon_day = user_request_inf['dates_year_mon_day']
                username = get_user_username(DB_NAME, 'users_vladimir', USER, PASSWORD, HOST, PORT, user_id)

                # Получаем платформу, если режим 'Ожидаемые', то ставим vladimirkoncert
                current_state = await state.get_state()
                if current_state != 'Program_State:expected_mode':
                    platform = get_platform(DB_NAME, 'users_vladimir', USER, PASSWORD, HOST, PORT, user_id)
                else:
                    platform = 'vladimirkoncert'

                # Получаем значение стартовой реферальной ссылки на диалог юзера с ботом
                args = message.get_args()

                await bot.send_message(message.chat.id, 'Нажмите на ссылку ⤵️', reply_markup=markup)
                # Декодируем часть ссылки на концерт и ищем соответствие в базе
                reference = decode_payload(args)

                for url_event, name_event, date_year_mon_day in zip(urls_payments_events, names_events, dates_year_mon_day):
                    if reference in url_event:
                        url_website_html = f''' <i><a href="{url_event}"><b>💸Приобретите билет по ссылке💸 </b></a></i> '''
                        await message.answer(url_website_html,  parse_mode=ParseMode.HTML, disable_web_page_preview=True) #здесь в  reference должен быть юзернейм, того кто создал ссылку
                        logging.info(f'Pay link sent to {username}({user_id}) on {url_event}')

                        action_time = str(datetime.now().replace(second=0, microsecond=0))
                        # Заносим действие юзера в БД
                        new_row = [user_id, username, name_event, date_year_mon_day, action_time, platform]
                        insert_row(DB_NAME, 'users_actions', USER, PASSWORD, HOST, PORT, new_row)
                        break
                pass
            else:
                await bot.send_message(message.chat.id, 'Бот перезапущен ✅', reply_markup=markup)
        else:

            # Получаем данные для записи юзера и пытаемся занести его в базу
            new_row = get_user_inf(message)
            recorded = insert_row(DB_NAME, 'users_vladimir', USER, PASSWORD, HOST, PORT, new_row)

            # Если юзер есть в базе, то просто обовнляем меню
            if not recorded:
                markup = create_main_menu()
                await bot.send_message(message.chat.id, 'Жду дальнейших указаний 🤖', reply_markup=markup)
            else:
                # Если его только занесли, то предлагаем выбрать город
                markup = change_town_markup()
                await bot.send_message(message.chat.id, 'Выберите город', reply_markup=markup)


# Функция фиксации города юзера
@dp.message_handler(lambda message: (message.text == "Иваново") or
                                    (message.text == "Владимир") or
                                    (message.text == "Кострома") or
                                    (message.text == "Ярославль"),
                    state='*')
async def update_user_town(message, state: FSMContext):

    # Сбрасываем все состояния
    task = asyncio.create_task(stop_states_and_set(state))
    status = await task

    await bot.send_message(chat_id=message.chat.id,
                           text=f'''Выбранный вами город "{message.text}"''')

    markup = create_main_menu()
    await bot.send_message(message.chat.id, 'Выбирайте что душе угодно 🙌', reply_markup=markup)

    async with state.proxy() as user_request_inf:
        user_request_inf['town'] = message.text


# Хэндлер вывода режимов ОС
@dp.message_handler(lambda message: "обратная связь" in message.text.lower(),
                     state='*')
async def feedback_branches(message, state: FSMContext):

    # Сбрасываем предыдущее состояние и устанавливаем expected_mode
    task = asyncio.create_task(stop_states_and_set(state, 'feedback'))
    status = await task

    # Отображаем виджеты
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    item1 = types.KeyboardButton("✏️Оставить отзыв и 📍Поставить оценку")
    item2 = types.KeyboardButton("📍Поставить оценку")
    markup.add(item1)
    markup.add(item2)

    await bot.send_message(message.chat.id, 'Выберите один из вариантов', reply_markup=markup)


# Обработка запроса на поиск событий по описанию 
@dp.message_handler(lambda message: "?" in message.text.lower(),
                     state='*')
async def feedback_branches(message, state: FSMContext):

    response = 'Пожалуйста введите более подробное описание 🤔'

    query = text_normalizer.normalize_query(message.text)

    if query:
        top_events = top_closest_meaning_event(query)

        # Форматируем вывод
        if isinstance(top_events, list):
            response = "Топ-3 похожих событий:\n\n" + "\n".join(
                f"{i+1}. {event}" for i, event in enumerate(top_events)
            )
        else:
            response = top_events  # Если вернулась строка с ошибкой

    # Отображаем виджеты
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    await bot.send_message(message.chat.id, response, reply_markup=markup)


# Хэндлер установки выбранного режима ОС
@dp.message_handler(lambda message: (message.text == "✏️Оставить отзыв и 📍Поставить оценку") or (message.text == "📍Поставить оценку"),
                    state=Program_State.feedback)
async def feedback_branches(message, state: FSMContext):

    feedback_type = message.text

    async with state.proxy() as user_feedback_dict:

        # Устанавливаем нужный режим ОС (*заполняем review для режима feedback_mark)
        if feedback_type == "✏️Оставить отзыв и 📍Поставить оценку":
            await bot.send_message(message.chat.id, 'Напишите отзыв!')
            await Program_State.feedback_review_mark.set()

        elif feedback_type == "📍Поставить оценку":

            user_feedback_dict['review'] = 'Empty'

            button1 = types.KeyboardButton('1')
            button2 = types.KeyboardButton('2')
            button3 = types.KeyboardButton('3')
            button4 = types.KeyboardButton('4')
            button5 = types.KeyboardButton('5')

            markup = types.ReplyKeyboardMarkup(resize_keyboard=True).row(button1, button2, button3, button4,
                                                                         button5)
            await bot.send_message(message.chat.id, 'Выберите оценку от 1 до 5', reply_markup=markup)
            await Program_State.feedback_mark.set()


# Хэндлер регистрации отзыва и вывод кнопок для выбора оценки
@dp.message_handler(state=Program_State.feedback_review_mark)
async def review_reg(message: types.Message, state: FSMContext):

    review_from_user = message.text
    review_from_user = review_from_user.strip()

    async with state.proxy() as user_feedback_dict:
        user_feedback_dict['review'] = review_from_user

    button1 = types.KeyboardButton('1')
    button2 = types.KeyboardButton('2')
    button3 = types.KeyboardButton('3')
    button4 = types.KeyboardButton('4')
    button5 = types.KeyboardButton('5')

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True).row(button1, button2, button3, button4, button5)

    await bot.send_message(message.chat.id, 'Выберите оценку от 1 до 5', reply_markup=markup)

    # Устанавливаем режим регистрации оценки
    await Program_State.feedback_mark.set()


# Функция занесения собранной ОС в БД
@dp.message_handler(state=Program_State.feedback_mark)
async def mark_reg_and_fill_db(message: types.Message, state: FSMContext):

    mark = message.text
    mark = mark.strip()

    await bot.send_message(message.chat.id, mark)

    async with state.proxy() as user_feedback_dict:
        user_id = str(message.from_user.id)
        review = user_feedback_dict['review']
        rating = mark
        feedback_time = str(message.date)

        try:
            feedbacks = pd.DataFrame(data=None, columns=['user_id',
                                                         'review',
                                                         'rating',
                                                         'feedback_time',])

            create_table(DB_NAME, 'feedbacks_bot', feedbacks, USER, PASSWORD, HOST, PORT)
        except:
            pass

        new_review_row = (user_id, review, rating, feedback_time)
        insert_row(DB_NAME, 'feedbacks_bot', USER, PASSWORD, HOST, PORT, new_review_row)

        # Збрасывает все состояния
        await state.reset_state()
        await state.finish()

        markup = create_main_menu()
        await bot.send_message(message.chat.id, 'Спасибо за отзыв!', reply_markup=markup)


# Функция изменения платформы для юзера в БД
@dp.message_handler(lambda message: (message.text == "Владимир Концерт") or
                                    (message.text == "Бар ЦЕХ") or
                                    (message.text == "Центр Классической Музыки"),
                    state='*')
async def update_platform(message, state: FSMContext):

    # Сбрасываем все состояния
    task = asyncio.create_task(stop_states_and_set(state))
    status = await task

    # Получаем информацию от юзера
    user_id = message.from_user.id
    new_platform = message.text

    await bot.send_message(chat_id=message.chat.id,
                           text=f'''Выбранная вами платформа "{new_platform}"📌''')

    markup = create_main_menu()
    await bot.send_message(message.chat.id, 'Выбирайте что душе угодно 🙌', reply_markup=markup)

    if new_platform == "Владимир Концерт":
        update_user_platform(DB_NAME, 'users_vladimir', USER, PASSWORD, HOST, PORT, user_id, 'vladimirkoncert')
    elif new_platform == "Бар ЦЕХ":
        update_user_platform(DB_NAME, 'users_vladimir', USER, PASSWORD, HOST, PORT, user_id, 'bar_zeh')
    elif new_platform == "Центр Классической Музыки":
        update_user_platform(DB_NAME, 'users_vladimir', USER, PASSWORD, HOST, PORT, user_id, 'ccm')

# Функция получения самых ожидаемых событий
@dp.message_handler(lambda message: "самые ожидаемые концерты" in message.text.lower(),
                    state='*')
async def get_expected_events(message, state: FSMContext):

    # Сбрасываем предыдущее состояние и устанавливаем expected_mode
    task = asyncio.create_task(stop_states_and_set(state, 'expected_mode'))
    status = await task

    names_events, urls_images_events, urls_payments_events, dates_day_mon, times_events, dates_year_mon_day = get_names_imgs_pays_lists(expected_events)

    # Отправляем медиагруппы
    task = asyncio.create_task(post_media_groups(message,
                                                 names_events,
                                                 urls_images_events,
                                                 urls_payments_events,
                                                 times_events,))
    status = await task

    async with state.proxy() as user_request_inf:
        user_request_inf['urls_payments_events'] = urls_payments_events
        user_request_inf['names_events'] = names_events
        user_request_inf['dates_year_mon_day'] = dates_year_mon_day
        pass


# Функция получения самых ожидаемых событий
@dp.message_handler(lambda message: (message.text == "Рассылкa_VladislavSoren_тест"),
                    state='*')
async def make_mailing_test(message, state: FSMContext):

    users_id_list = my_accounts + others_accounts
    markup = create_main_menu()

    for users_id in users_id_list:

        try:
            await bot.send_message(
                chat_id=users_id,
                text=messages.mailing_message,
                reply_markup=markup)
        except:
            pass


# Функция получения самых ожидаемых событий
@dp.message_handler(lambda message: (message.text == "Рассылкa_VladislavSoren"),
                    state='*')
async def make_mailing(message, state: FSMContext):

    markup = create_main_menu()

    users_vladimir = get_table(DB_NAME, 'users_vladimir', USER, PASSWORD, HOST, PORT)
    users_id_list = users_vladimir['user_id'].values

    for users_id in users_id_list:

        try:
            await bot.send_message(
                chat_id=users_id,
                text=messages.mailing_message,
                reply_markup=markup)
        except:
            pass


# Функция получения афиши
@dp.message_handler(lambda message: (message.text == "Афиша"),
                    state='*')
async def get_afish_events(message, state: FSMContext):

    # Сбрасываем предыдущее состояние и устанавливаем expected_mode
    task = asyncio.create_task(stop_states_and_set(state, 'afish_mode'))
    status = await task

    names_events, urls_images_events, urls_payments_events, dates_day_mon, times_events, dates_year_mon_day = get_names_imgs_pays_lists(afish_events)

    # Отправляем медиагруппы
    task = asyncio.create_task(post_media_groups(message,
                                                 names_events,
                                                 urls_images_events,
                                                 urls_payments_events,
                                                 times_events,))
    status = await task

    async with state.proxy() as user_request_inf:
        user_request_inf['urls_payments_events'] = urls_payments_events
        user_request_inf['names_events'] = names_events
        user_request_inf['dates_year_mon_day'] = dates_year_mon_day


# Функция получения календаря
@dp.message_handler(lambda message: "календарь" in message.text.lower(),
                    state='*')
async def get_calendar(message, state: FSMContext):

    # Получаем информацию от юзера
    user_id = message.from_user.id

    # Получаем таблицу событий под выбранную юзером платформу
    events_table_name = get_events_table_for_platform('users_vladimir', USER, PASSWORD, HOST, PORT, user_id)

    task = asyncio.create_task(telegramcalendar.create_calendar(events_table_name))

    await bot.send_message(
        chat_id=message.chat.id,
        text=messages.calendar_message,
        reply_markup=await task)


# Функция перезапуска бота
@dp.message_handler(lambda message: (message.text == "Перезапустить бота"),
                    state='*')
async def change_platform(message, state: FSMContext):
    markup = create_main_menu()
    await bot.send_message(message.chat.id, '/start', reply_markup=markup)


# Функция смены платформы
@dp.message_handler(lambda message: "сменить платформу" in message.text.lower(),
                    state='*')
async def change_platform(message, state: FSMContext):
    markup = change_platform_markup()
    await bot.send_message(message.chat.id, 'Выберите платформу', reply_markup=markup)


# Функция смены города
@dp.message_handler(lambda message: (message.text == "Сменить город"),
                    state='*')
async def change_town(message, state: FSMContext):
    markup = change_town_markup()
    await bot.send_message(message.chat.id, 'Выберите город', reply_markup=markup)


# Функция обработки "Прочее"
@dp.message_handler(lambda message: (message.text == "Прочее"),
                    state='*')
async def others(message, state: FSMContext):

    await bot.send_message(chat_id=message.chat.id,
                           text=message.text)


# Ловим нажатие на календарь
@dp.callback_query_handler(state='*')
async def event_callback(callback: types.CallbackQuery, state: FSMContext):

    # Сбрасываем предыдущее состояние и устанавливаем expected_mode
    task = asyncio.create_task(stop_states_and_set(state, 'calendar_mode'))
    status = await task

    # Получаем кортэж с информацией выбранной даты вида ['CALENDAR', 'DAY', '2023', '3', '29']
    callback_data_tuple = utils.separate_callback_data(callback.data)
    kind = callback_data_tuple[0]

    # Если нулевой элемент 'CALENDAR'
    if kind == messages.CALENDAR_CALLBACK:
        task = asyncio.create_task(inline_calendar_handler(callback))
        urls_payments_events, names_events, dates_year_mon_day = await task

        # Если выбрана дата БЕЗ событий, то словарь сотояний НЕ заполняется
        if urls_payments_events[0] != 'None_default':
            async with state.proxy() as user_request_inf:
                user_request_inf['urls_payments_events'] = urls_payments_events
                user_request_inf['names_events'] = names_events
                user_request_inf['dates_year_mon_day'] = dates_year_mon_day

                (_, action, year, month, day) = utils.separate_callback_data(callback.data)
                curr_date = datetime(int(year), int(month), int(day))
                user_request_inf['date'] = str(curr_date)[:10]
        else:
            pass
    else:
        await bot.send_message(chat_id=callback.from_user.id,
                               text=callback.data)





# Функция отправки медиагрупп юзеру
async def post_media_groups(callback,
                            names_events,
                            urls_images_events,
                            urls_payments_events,
                            times_events,):

    # Для хранения информации событий БЕЗ фото
    names_events_no_img = []
    times_events_no_img = []
    urls_payments_events_no_img = []

    media_count = 0
    media = types.MediaGroup()
    for name_event, url_photo, url_website, time_event in zip(names_events,
                                                  urls_images_events,
                                                  urls_payments_events,
                                                  times_events,):

        # Пока просто костыльно шлём нахер такую дурь
        if (url_website == 'None') or (name_event == 'None'):
            continue
        # Есликривая ссылка на оплату, то тоже шлём нахер
        elif url_website == 'Bad':
            continue
        # Если НЕТ фото или ссылка на него КРИВАЯ, то добавляем в очередь постинга БЕЗ изображения
        elif (url_photo == 'None') or (url_photo == 'Bad'):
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
                await bot.send_media_group(callback.from_user.id, media=media)
                media = types.MediaGroup()
                media_count = 0

    if len(media.media) != 0:
        await bot.send_media_group(callback.from_user.id, media=media)
    await bot.send_message(chat_id=callback.from_user.id,
                           text='Для приобретения билета выберите постер и нажмите на ссылку "Купить билет"🎫')

    # Формируем сообщения для событий без постеров
    text_inf = ''
    count = 1
    for name_event, time_event, url_website in zip(names_events_no_img,
                                                    times_events_no_img,
                                                    urls_payments_events_no_img,):
        text_inf = text_inf + f'''{count}. <b>{name_event}</b>\nВремя: <i>{time_event}</i>\n<a href="{url_website}">💸КУПИТЬ БИЛЕТ💸</a>\n\n'''
        count += 1

    # И если такие были, т.е. текст наполнился, то отправляем сообщение
    if text_inf != '':
        await bot.send_message(chat_id=callback.from_user.id,
                               text=text_inf,
                               disable_web_page_preview=True,
                               parse_mode=ParseMode.HTML,)

    return 'Ready!'


# Возвращаем события на выбранную дату
async def inline_calendar_handler(callback):
    
    # Получаем информацию от юзера
    user_id = callback.from_user.id

    # По умолчанию возвращаемые значения равные нампи массиву с элементом None_default
    urls_payments_events = np.array(['None_default'])
    names_events = np.array(['None_default'])
    dates_year_mon_day = np.array(['None_default'])

    # Получаем название таблицы событий под выбранную юзером платформу
    events_table_name = get_events_table_for_platform('users_vladimir', USER, PASSWORD, HOST, PORT, user_id)

    task = asyncio.create_task(telegramcalendar.process_calendar_selection(callback, bot, events_table_name))
    selected, date = await task

    # Если дата выбрана, то возвращаем коллаж событий
    if selected:
        await bot.send_message(chat_id=user_id,
                        text=messages.calendar_response_message % (date.strftime("%d/%m/%Y")))
        date = str(date)[:10]

        # Получаем информацию о событиях на выбранную дату
        cols = 'names, urls_images, urls_payments, times_events, dates_year_mon_day'
        df_events_by_date = get_rows_by_date(DB_NAME, events_table_name, USER, PASSWORD, HOST, PORT, date, cols)

        # Если в базе есть информация о событиях на указанный день
        if len(df_events_by_date) != 0:
            names_events = df_events_by_date['names'].values
            urls_images_events = df_events_by_date['urls_images'].values
            urls_payments_events = df_events_by_date['urls_payments'].values
            times_events = df_events_by_date['times_events'].values
            dates_year_mon_day = df_events_by_date['dates_year_mon_day'].values

            # Отправляем медиагруппы
            task = asyncio.create_task(post_media_groups(callback,
                                                         names_events,
                                                         urls_images_events,
                                                         urls_payments_events,
                                                         times_events,))
            status = await task
        else:
            await bot.send_message(chat_id=callback.from_user.id,
                                   text='На данную дату нет мероприятий, попробуйте другую.')

    return urls_payments_events, names_events, dates_year_mon_day


# Обработка запроса на поиск событий по описанию 
@dp.message_handler(state='*')
async def search_by_text_query(message: types.Message, state: FSMContext):
    response = 'Пожалуйста введите более подробное описание 🤔'
    
    query = text_normalizer.normalize_query(message.text)
    
    if query and len(query) > 2:
        top_events: List[EventsVladimir] = top_closest_meaning_event(query)
        
        # Форматируем вывод
        formatted_events = []
        
        for event in top_events:

            if not event.urls_payments:
                continue

            # Ограничиваем название до 100 символов
            event_name = event.names
            if len(event_name) > 100:
                event_name = event_name[:97] + "..."
            
            # Форматируем дату и время
            date_info = event.dates_day_mon or "не указано"
            time_info = f"⏰ {event.times_events}" if event.times_events else "⏰ не указано"
            date_time_line = f"📅 {date_info} | {time_info}"
            
            # Форматируем место
            place_info = text_normalizer.clean_place_text(event.places)
            place_info = place_info or "не указано"
            place_line = f"📍 Место: {place_info}"
            
            # Форматируем ссылку (предполагаем, что она всегда есть)
            link_line = f"🔗 Ссылка: [перейти]({event.urls_payments})"
            
            # Собираем событие
            event_text = (
                f"🎭 {event_name}\n"
                f"{date_time_line}\n"
                f"{place_line}\n"
                f"{link_line}"
            )
            
            formatted_events.append(event_text)
        
            # Если нашли 5 подходящих события, то переходим к выводу
            if len(formatted_events) >= 5:
                break 

        # Объединяем все события с разделителем
        response = "🤖 Рекомендую сходить на:\n\n" + \
                   f"\n{'-' * 40}\n".join(formatted_events)
    
    # Отображаем виджеты
    markup = create_main_menu()
    await message.answer(
        response, 
        reply_markup=markup, 
        parse_mode="Markdown",
        disable_web_page_preview=True,    
    )


logging.warning(f"Finish config handlers and functions")

if __name__ == '__main__':
    from text_ai.tools import initialize_service

    initialize_service()

    logging.warning(f"Start polling")
    executor.start_polling(dp, skip_updates=True)
    logging.warning(f"Finish polling")

