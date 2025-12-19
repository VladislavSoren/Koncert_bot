import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import time

import parser_vladimirkoncert

from conf.settings import (
    BREAK_TIME_SEC,
    URL_IVANOVO,
    URL_VLADIMIR,
)
from db.config import DB_NAME, USER, PASSWORD, HOST, PORT
from db.tools import get_table_size
from db.models import EventsIvanovo, EventsVladimir
from tools import clean_chrome_tmp

from log_pars_config import logger_parser


def parse_ivanovo():
    website_all_events = f'{URL_IVANOVO}/shows'
    base_site_path = URL_IVANOVO
    target_table_in_DB = 'events_ivanovo'

    table_size_before_pars = get_table_size(DB_NAME, target_table_in_DB, USER, PASSWORD, HOST, PORT)

    parser_vladimirkoncert.parse_events(website_all_events, base_site_path, target_table_in_DB, EventsIvanovo)

    table_size_after_pars = get_table_size(DB_NAME, target_table_in_DB, USER, PASSWORD, HOST, PORT)
    logger_parser.info(f"events size before parsing - {table_size_before_pars}")
    logger_parser.info(f"events size after parsing - {table_size_after_pars}")

def parse_vladimir():
    website_all_events = f'{URL_VLADIMIR}/shows'
    base_site_path = URL_VLADIMIR
    target_table_in_DB = 'events_vladimir'

    table_size_before_pars = get_table_size(DB_NAME, target_table_in_DB, USER, PASSWORD, HOST, PORT)

    parser_vladimirkoncert.parse_events(website_all_events, base_site_path, target_table_in_DB, EventsVladimir)

    table_size_after_pars = get_table_size(DB_NAME, target_table_in_DB, USER, PASSWORD, HOST, PORT)
    logger_parser.info(f"events size before parsing - {table_size_before_pars}")
    logger_parser.info(f"events size after parsing - {table_size_after_pars}")


while True:
    logger_parser.info("Start")
    print('Parser has started!')

    try:
        # Очистка НЕ нужных временных файлов
        clean_chrome_tmp()

        parse_ivanovo()

        parse_vladimir()

    except Exception as e:
        error_msg = f"PARSER CRASHED BY UNHANDLED ERROR: {e}, NOW WAITING {BREAK_TIME_SEC}"
        logger_parser.exception(error_msg)
        print(error_msg)

    time.sleep(BREAK_TIME_SEC)
