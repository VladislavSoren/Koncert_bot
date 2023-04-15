import logging
import os
import time

from dotenv import load_dotenv, find_dotenv

import parser_CCM
import parser_vladimirkoncert
import parser_bar_zeh
from calendar_bot.DB_functions import get_table_size

# Конфиденциальные данные
load_dotenv(find_dotenv()) # погрузка .env
USER = os.getenv('USER')
PASSWORD = os.getenv('PASSWORD')
HOST = os.getenv('HOST')
PORT = os.getenv('PORT')

while True:

# БЛОК ПАРСИНГА ЦКМ
    website_all_events = 'https://vgso.ru/?menu=concert&group=704'
    base_site_path = 'https://vgso.ru'
    target_table_in_DB = 'events_ccm'

    table_size_before_pars = get_table_size('koncert_bot', target_table_in_DB, USER, PASSWORD, HOST, PORT)
    logging.info(f"Start_parsing_CCM")
    global_parsing_time = time.time()
    inf_dict = parser_CCM.get_inf_all_events(website_all_events, base_site_path, target_table_in_DB)
    logging.info(f"Parsing time CCM : {time.time() - global_parsing_time}")
    table_size_after_pars = get_table_size('koncert_bot', target_table_in_DB, USER, PASSWORD, HOST, PORT)
    logging.info(f"events_ccm size before parsing - {table_size_before_pars}")
    logging.info(f"events_ccm size after parsing - {table_size_after_pars}")
    time.sleep(10)
# //////////////////////////////////////////////////////////////////////////////////////////////////////////////////


# БЛОК ПАРСИНГА vladimirkoncert
    website_all_events = 'https://vladimirkoncert.ru/shows'
    base_site_path = 'https://vladimirkoncert.ru'
    target_table_in_DB = 'events_vladimir'

    # ////////////// Раздел парсинга expected_events и afish_events ////////////////
    # Получаем размеры таблиц до порсинга
    table_size_expected_before_pars = get_table_size('koncert_bot', 'expected_events_vladimir', USER, PASSWORD, HOST, PORT)
    table_size_afish_before_pars = get_table_size('koncert_bot', 'afish_events_vladimir', USER, PASSWORD, HOST, PORT)

    # Парсинг данных
    logging.info(f"Start parsing expected and afish events")
    global_parsing_time = time.time()
    parser_vladimirkoncert.get_inf_expected_and_afish(base_site_path, 'expected_events_vladimir', 'afish_events_vladimir')
    logging.info(f"Parsing time expected and afish events : {time.time() - global_parsing_time}")

    # Логгируем информцаию об expected_events
    table_size_expected_after_pars = get_table_size('koncert_bot', 'expected_events_vladimir', USER, PASSWORD, HOST, PORT)
    logging.info(f"expected events size before parsing - {table_size_expected_before_pars}")
    logging.info(f"expected events size after parsing - {table_size_expected_after_pars}")

    # Логгируем информцаию об afish_events
    table_size_expected_after_pars = get_table_size('koncert_bot', 'afish_events_vladimir', USER, PASSWORD, HOST, PORT)
    logging.info(f"afish events size before parsing - {table_size_afish_before_pars}")
    logging.info(f"afish events size after parsing - {table_size_expected_after_pars}")

    # ////////////// Раздел парсинга events_vladimir ////////////////
    table_size_before_pars = get_table_size('koncert_bot', target_table_in_DB, USER, PASSWORD, HOST, PORT)

    logging.info(f"Start parsing expected events")
    global_parsing_time = time.time()
    inf_dict = parser_vladimirkoncert.get_inf_all_events(website_all_events, base_site_path, target_table_in_DB)

    # Логгируем информцаию об expected_events
    table_size_expected_after_pars = get_table_size('koncert_bot', 'expected_events_vladimir', USER, PASSWORD, HOST, PORT)
    logging.info(f"expected events size before parsing - {table_size_expected_before_pars}")
    logging.info(f"expected events size after parsing - {table_size_expected_after_pars}")

    logging.info(f"Parsing time vladimirkoncert : {time.time() - global_parsing_time}")
    time.sleep(3600)
    # //////////////////////////////////////////////////////////////////////////////////////////////////////////////////


    # ////////////// Раздел парсинга bar_zeh ////////////////
    # website_all_events = 'https://xn----7sbcs7c6af.xn--p1ai/'
    # base_site_path = 'https://xn----7sbcs7c6af.xn--p1ai/'
    # target_table_in_DB = 'events_bar_zeh'
    #
    # # Получаем размеры таблиц до порсинга
    # table_size_before_pars = get_table_size('koncert_bot', target_table_in_DB, USER, PASSWORD, HOST, PORT)
    #
    # # Парсим события
    # logging.info(f"Start parsing events_bar_zeh")
    # global_parsing_time = time.time()
    # inf_dict = parser_bar_zeh.get_inf_all_events(website_all_events, target_table_in_DB)
    #
    # # Логгируем информцаию об expected_events
    # table_size_after_pars = get_table_size('koncert_bot', target_table_in_DB, USER, PASSWORD, HOST, PORT)
    # logging.info(f"events_bar_zeh size before parsing - {table_size_before_pars}")
    # logging.info(f"events_bar_zeh size after parsing - {table_size_after_pars}")
    #
    # logging.info(f"Parsing time events_bar_zeh : {time.time() - global_parsing_time}")
    # time.sleep(10)