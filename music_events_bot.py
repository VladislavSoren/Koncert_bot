from html import escape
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
from conf.settings import (
    API_TOKEN, 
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

# Функции работы с БД
from db.tools import *
from db.models import (
    EventsIvanovo,
    EventsVladimir,
    EventsYar,
    EventsKostroma,
    UsersVladimir,
)
from datetime import datetime
from utils.users_for_test import my_accounts, others_accounts, lapca
from text_ai.tools import text_normalizer, top_closest_meaning_event
from utils.cache import cache_result

import logging


# Параметры логирования
logging.basicConfig(filename="./logs/main_app.log",
                    filemode="w",
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    level=logging.INFO)

logging.warning(f"Finish logging config")

expected_events = 'expected_events_vladimir'
afish_events = 'afish_events_vladimir'


EventsIvanovo.__tablename__

PLATFORMS_MODELS_DICT = {
    EventsIvanovo.__tablename__: EventsIvanovo,
    EventsVladimir.__tablename__: EventsVladimir,
    EventsYar.__tablename__: EventsYar,
    EventsKostroma.__tablename__: EventsKostroma,
}


class Program_State(StatesGroup):
    expected_mode = State()  # Режим обратной связи
    afish_mode = State()
    calendar_mode = State()
    feedback = State()  # Режим обратной связи (общий)
    feedback_review_mark = State() # Режим фиксации отзыва
    feedback_mark = State()  # Режим фиксации оценки


# Создание экземпляра бота
bot = Bot(token=API_TOKEN, timeout=30)
storage = MemoryStorage()
dp = Dispatcher(bot, storage=storage)

logging.warning(f"Finish config of bot")

def create_main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    item0 = types.KeyboardButton("📅 Календарь", )
    item1 = types.KeyboardButton("🔄 Сменить город", )
    # item2 = types.KeyboardButton("❤️ Самые ожидаемые концерты", )
    
    item3 = types.KeyboardButton("🍪 Обратная связь", )
    item4 = types.KeyboardButton("🎁 Донат на развитие", )

    markup.add(item0)
    markup.add(item1)
    # markup.add(item2)
    markup.add(item3, item4)

    return markup


def change_platform_markup():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    item1 = types.KeyboardButton(IVANOVO)
    item2 = types.KeyboardButton(VLADIMIR)
    item3 = types.KeyboardButton(YAR)
    item4 = types.KeyboardButton(KOSTROMA)
    markup.add(item1, item2)
    markup.add(item3, item4)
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
        name_img_pay = get_row_by_name_and_date(DB_NAME, EventsVladimir.__tablename__, USER, PASSWORD, HOST, PORT, cols,  name, date_day_mon)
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
        VLADIMIR,
        EventsVladimir.__tablename__,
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


async def donate_command(message: types.Message, state: FSMContext):
    await bot.send_message(message.chat.id, messages.donate_text, reply_markup=create_main_menu(), disable_web_page_preview=True)


# Инициализация пользователя ИЛИ отправка ссылки на выбранный концерт
async def handler_start(message: types.Message, state: FSMContext):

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
                username = get_user_username(DB_NAME, UsersVladimir.__tablename__, USER, PASSWORD, HOST, PORT, user_id)

                # Получаем город, если режим 'Ожидаемые', то ставим vladimirkoncert
                current_state = await state.get_state()
                if current_state != 'Program_State:expected_mode':
                    platform = get_platform(DB_NAME, UsersVladimir.__tablename__, USER, PASSWORD, HOST, PORT, user_id)
                else:
                    platform = EventsVladimir.__tablename__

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
            recorded = insert_row(DB_NAME, UsersVladimir.__tablename__, USER, PASSWORD, HOST, PORT, new_row)

            # Если юзер есть в базе, то просто обовнляем меню
            if not recorded:
                markup = create_main_menu()
                await bot.send_message(message.chat.id, messages.request_to_action, reply_markup=markup)
            else:
                # Если его только занесли, то предлагаем выбрать город
                markup = change_platform_markup()
                await bot.send_message(message.chat.id, messages.choose_city, reply_markup=markup)


# Хэндлер вывода режимов ОС
async def feedback_choice(message, state: FSMContext):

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


# Хэндлер установки выбранного режима ОС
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
async def update_platform(message, state: FSMContext):

    # Сбрасываем все состояния
    task = asyncio.create_task(stop_states_and_set(state))
    status = await task

    # Получаем информацию от юзера
    user_id = message.from_user.id
    new_platform = message.text

    await bot.send_message(chat_id=message.chat.id,
                           text=f'''Выбранный вами город "{new_platform}"📌''')

    markup = create_main_menu()
    await bot.send_message(message.chat.id, messages.request_to_action, reply_markup=markup)

    if new_platform == IVANOVO:
        update_user_platform(DB_NAME, UsersVladimir.__tablename__, USER, PASSWORD, HOST, PORT, user_id, EventsIvanovo.__tablename__)
    elif new_platform == VLADIMIR:
        update_user_platform(DB_NAME, UsersVladimir.__tablename__, USER, PASSWORD, HOST, PORT, user_id, EventsVladimir.__tablename__)
    elif new_platform == YAR:
        update_user_platform(DB_NAME, UsersVladimir.__tablename__, USER, PASSWORD, HOST, PORT, user_id, EventsYar.__tablename__)
    elif new_platform == KOSTROMA:
        update_user_platform(DB_NAME, UsersVladimir.__tablename__, USER, PASSWORD, HOST, PORT, user_id, EventsKostroma.__tablename__)
    else:
        update_user_platform(DB_NAME, UsersVladimir.__tablename__, USER, PASSWORD, HOST, PORT, user_id, EventsVladimir.__tablename__)


# Функция получения самых ожидаемых событий
async def make_mailing_test(message, state: FSMContext):

    users_id_list = my_accounts + others_accounts
    markup = create_main_menu()

    for users_id in users_id_list:

        try:
            await bot.send_message(
                chat_id=users_id,
                text=messages.mailing_message,
                reply_markup=markup,
                parse_mode='HTML',
            )
        except:
            pass


# Функция получения самых ожидаемых событий
async def make_mailing(message, state: FSMContext):

    markup = create_main_menu()

    users_vladimir = get_table(DB_NAME, UsersVladimir.__tablename__, USER, PASSWORD, HOST, PORT)
    users_id_list = users_vladimir['user_id'].values

    for users_id in users_id_list:

        try:
            await bot.send_message(
                chat_id=users_id,
                text=messages.mailing_message,
                reply_markup=markup,
                parse_mode='HTML',
            )
        except:
            pass


async def make_mailing_lapca(message, state: FSMContext):

    users_id_list = lapca
    # users_id_list = my_accounts
    markup = create_main_menu()

    for users_id in users_id_list:

        try:
            await bot.send_message(
                chat_id=users_id,
                text=messages.mailing_message_lapca,
                reply_markup=markup,
                parse_mode='HTML',
            )

            await bot.send_message(
                chat_id=users_id,
                text=messages.mailing_message_lapca_tree,
                reply_markup=markup,
                parse_mode='HTML',
            )
        except:
            pass


# Функция получения календаря
async def get_calendar(message, state: FSMContext):

    # Получаем информацию от юзера
    user_id = message.from_user.id

    # Получаем таблицу событий под выбранную юзером город
    events_table_name = get_platform(DB_NAME, UsersVladimir.__tablename__, USER, PASSWORD, HOST, PORT, user_id)

    task = asyncio.create_task(telegramcalendar.create_calendar(events_table_name))

    await bot.send_message(
        chat_id=message.chat.id,
        text=messages.calendar_message,
        reply_markup=await task)


# Функция перезапуска бота
async def restart_bot(message, state: FSMContext):
    markup = create_main_menu()
    await bot.send_message(message.chat.id, '/start', reply_markup=markup)


# Функция смены платформы
async def change_platform(message, state: FSMContext):
    markup = change_platform_markup()
    await bot.send_message(message.chat.id, messages.choose_city, reply_markup=markup)


# Ловим нажатие на календарь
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

    # Получаем название таблицы событий под выбранную юзером город
    events_table_name = get_platform(DB_NAME, UsersVladimir.__tablename__, USER, PASSWORD, HOST, PORT, user_id)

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


@cache_result(ttl=600)
def log_unique_search(user_id, username, query, platform):
    action_time = str(datetime.now().replace(second=0, microsecond=0))
    new_row = [user_id, username, query, 'None', action_time, platform]
    insert_row(DB_NAME, 'users_actions', USER, PASSWORD, HOST, PORT, new_row)


# Обработка запроса на поиск событий по описанию 
async def search_by_text_query(message: types.Message, state: FSMContext):
    response = 'Пожалуйста введите более подробное описание 🤔'
    
    query = text_normalizer.normalize_query(message.text)
    
    if query and len(query) > 2:

        user_id = message.from_user.id
        table_name = get_platform(DB_NAME, UsersVladimir.__tablename__, USER, PASSWORD, HOST, PORT, user_id)
        model = PLATFORMS_MODELS_DICT[table_name]

        try:
            top_events = await asyncio.to_thread(top_closest_meaning_event, query, model)
        except Exception:
            logging.exception("Ошибка семантического поиска")
            await message.answer("Поиск временно недоступен, попробуйте позднее")
            return
        await asyncio.to_thread(log_unique_search,
            user_id, 
            message.from_user.username,
            query,
            model.__tablename__,
        )

        formatted_events = []
        
        for event in top_events:

            if not event["urls_payments"]:
                continue

            # Ограничиваем название до 100 символов
            event_name = event["names"] or "Без названия"
            if len(event_name) > 100:
                event_name = event_name[:97] + "..."
            event_name = escape(event_name)
            
            # Форматируем дату и время
            date_info = event["dates_day_mon"] or "не указано"
            time_info = f'⏰ {event["times_events"]}' if event["times_events"] else "⏰ не указано"
            date_time_line = f"📅 {date_info} | {time_info}"
            
            # Форматируем место
            place_info = text_normalizer.clean_place_text(event["places"])
            place_info = place_info or "не указано"
            place_line = f"📍 Место: {place_info}"
            
            # Форматируем ссылку (предполагаем, что она всегда есть)
            link_line = f'🔗 Ссылка: <a href="{escape(event["urls_payments"], quote=True)}">перейти</a>'
            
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
        response = f"\n{'-' * 40}\n".join(formatted_events) or "Подходящих мероприятий не найдено"
    
    # Отображаем виджеты
    markup = create_main_menu()
    await message.answer(
        response, 
        reply_markup=markup, 
        parse_mode="HTML",
        disable_web_page_preview=True,    
    )


def setup_handlers():
    """
    Регистрация всех хендлеров в правильном порядке
    Порядок ВАЖЕН: от самых специфичных к самым общим
    """
    
    # 1. КОМАНДЫ (commands= имеют высокий приоритет)
    dp.register_message_handler(
        handler_start, 
        commands=["start"], 
        state='*'
    )
    
    # 2. КОНКРЕТНЫЕ СОСТОЯНИЯ FSM (имеют высший приоритет для своего состояния)
    # Обратная связь - выбор действия
    dp.register_message_handler(
        feedback_branches,
        lambda message: message.text in ("✏️Оставить отзыв и 📍Поставить оценку", "📍Поставить оценку"),
        state=Program_State.feedback
    )
    
    # Обратная связь - отзыв
    dp.register_message_handler(
        review_reg,
        state=Program_State.feedback_review_mark
    )
    
    # Обратная связь - оценка
    dp.register_message_handler(
        mark_reg_and_fill_db,
        state=Program_State.feedback_mark
    )
    
    # 3. СПЕЦИФИЧНЫЕ ТЕКСТОВЫЕ СООБЩЕНИЯ С state='*'
    # Выбор города (точное совпадение)
    dp.register_message_handler(
        update_platform,
        lambda message: message.text in (IVANOVO, VLADIMIR, YAR, KOSTROMA),
        state='*'
    )
    
    # Рассылка тест (точное совпадение)
    dp.register_message_handler(
        make_mailing_test,
        lambda message: message.text == "Рассылкa_VladislavSoren_тест",
        state='*'
    )
    
    # Рассылка основная (точное совпадение)
    dp.register_message_handler(
        make_mailing,
        lambda message: message.text == "Рассылкa_VladislavSoren",
        state='*'
    )

    dp.register_message_handler(
        make_mailing_lapca,
        lambda message: message.text == "Рассылкa_lapca",
        state='*'
    )
    
    # Перезапустить бота (точное совпадение)
    dp.register_message_handler(
        restart_bot,
        lambda message: message.text == "Перезапустить бота",
        state='*'
    )
    
    # 4. ТЕКСТ С КЛЮЧЕВЫМИ СЛОВАМИ С state='*'
    # Донат - должен быть ДО search_by_text_query
    dp.register_message_handler(
        donate_command,
        lambda message: "донат" in message.text.lower(),
        state='*'  # ловим в ЛЮБОМ состоянии
    )
    
    # Обратная связь (ключевое слово)
    dp.register_message_handler(
        feedback_choice,
        lambda message: "обратная связь" in message.text.lower(),
        state='*'
    )
    
    # Календарь (ключевое слово)
    dp.register_message_handler(
        get_calendar,
        lambda message: "календарь" in message.text.lower(),
        state='*'
    )
    
    # Сменить город (ключевое слово)
    dp.register_message_handler(
        change_platform,
        lambda message: "сменить город" in message.text.lower(),
        state='*'
    )
    
    # 5. САМЫЙ ОБЩИЙ ХЕНДЛЕР - поиск по тексту
    # Регистрируется ПОСЛЕ ВСЕХ специфичных хендлеров
    dp.register_message_handler(
        search_by_text_query,
        state='*',
        content_types=types.ContentTypes.TEXT  # только текстовые сообщения
    )
    
    # 6. CALLBACK ХЕНДЛЕР (отдельный тип)
    dp.register_callback_query_handler(
        event_callback,
        state='*'
    )

# Вызов функции настройки
setup_handlers()


logging.info(f"Finish config handlers and functions")


if __name__ == '__main__':
    from text_ai.tools import initialize_service

    initialize_service(EventsIvanovo)
    initialize_service(EventsVladimir)
    initialize_service(EventsYar)
    initialize_service(EventsKostroma)

    logging.warning(f"Start polling")
    executor.start_polling(dp, skip_updates=True)
    logging.warning(f"Finish polling")
