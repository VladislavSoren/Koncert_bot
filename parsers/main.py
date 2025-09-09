import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import time

import parser_CCM
import parser_vladimirkoncert

from conf.settings import BREAK_TIME_SEC
from db.db_config import DB_NAME, USER, PASSWORD, HOST, PORT
from db.tools import get_table_size
from tools import clean_chrome_tmp

from log_pars_config import logger_parser


while True:
    logger_parser.info("Start")
    print('Parser has started!')

    try:
        # Очистка НЕ нужных временных файлов
        clean_chrome_tmp()

        # БЛОК ПАРСИНГА ЦКМ
        website_all_events = 'https://vgso.ru/?menu=concert&group=704'
        base_site_path = 'https://vgso.ru'
        target_table_in_DB = 'events_ccm'

        table_size_before_pars = get_table_size(DB_NAME, target_table_in_DB, USER, PASSWORD, HOST, PORT)
        _ = parser_CCM.get_inf_all_events(website_all_events, base_site_path, target_table_in_DB)

        table_size_after_pars = get_table_size(DB_NAME, target_table_in_DB, USER, PASSWORD, HOST, PORT)
        logger_parser.info(f"events_ccm size before parsing - {table_size_before_pars}")
        logger_parser.info(f"events_ccm size after parsing - {table_size_after_pars}")
        # //////////////////////////////////////////////////////////////////////////////////////////////////////////////////


        # БЛОК ПАРСИНГА vladimirkoncert
        website_all_events = 'https://vladimirkoncert.ru/shows'
        base_site_path = 'https://vladimirkoncert.ru'
        target_table_in_DB = 'events_vladimir'

        # ////////////// Раздел парсинга expected_events и afish_events ////////////////
        # Получаем размеры таблиц до порсинга
        table_size_expected_before_pars = get_table_size(DB_NAME, 'expected_events_vladimir', USER, PASSWORD, HOST, PORT)
        table_size_afish_before_pars = get_table_size(DB_NAME, 'afish_events_vladimir', USER, PASSWORD, HOST, PORT)

        # Парсинг данных
        parser_vladimirkoncert.get_inf_expected_and_afish(base_site_path, 'expected_events_vladimir', 'afish_events_vladimir')

        # Логгируем информцаию об expected_events
        table_size_expected_after_pars = get_table_size(DB_NAME, 'expected_events_vladimir', USER, PASSWORD, HOST, PORT)
        logger_parser.info(f"expected events size before parsing - {table_size_expected_before_pars}")
        logger_parser.info(f"expected events size after parsing - {table_size_expected_after_pars}")

        # Логгируем информцаию об afish_events
        table_size_expected_after_pars = get_table_size(DB_NAME, 'afish_events_vladimir', USER, PASSWORD, HOST, PORT)
        logger_parser.info(f"afish events size before parsing - {table_size_afish_before_pars}")
        logger_parser.info(f"afish events size after parsing - {table_size_expected_after_pars}")

        # ////////////// Раздел парсинга events_vladimir ////////////////
        table_size_before_pars = get_table_size(DB_NAME, target_table_in_DB, USER, PASSWORD, HOST, PORT)

        inf_dict = parser_vladimirkoncert.get_inf_all_events(website_all_events, base_site_path, target_table_in_DB)

        # Логгируем информцаию об expected_events
        table_size_after_pars = get_table_size(DB_NAME, target_table_in_DB, USER, PASSWORD, HOST, PORT)
        logger_parser.info(f"events size before parsing - {table_size_before_pars}")
        logger_parser.info(f"events size after parsing - {table_size_after_pars}")
    except Exception as e:
        error_msg = f"PARSER CRASHED BY UNHANDLED ERROR: {e}, NOW WAITING {BREAK_TIME_SEC}"
        logger_parser.exception(error_msg)
        print(error_msg)

    time.sleep(BREAK_TIME_SEC)
    # //////////////////////////////////////////////////////////////////////////////////////////////////////////////////
