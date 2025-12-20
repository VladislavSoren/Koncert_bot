import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import time

import parser_vladimirkoncert

from conf.settings import (
    BREAK_TIME_SEC,
    URL_IVANOVO,
    URL_VLADIMIR,
    URL_YAR,
    URL_KOSTROMA,
)
from db.config import DB_NAME, USER, PASSWORD, HOST, PORT
from db.tools import get_table_size
from db.models import (
    EventsIvanovo, 
    EventsVladimir,
    EventsYar,
    EventsKostroma,
)
from tools import clean_chrome_tmp

from log_pars_config import logger_parser


def parse(base_url: str, model: EventsIvanovo | EventsVladimir | EventsYar | EventsKostroma):
    website_all_events = f'{base_url}/shows'

    table_size_before_pars = get_table_size(DB_NAME, model.__tablename__, USER, PASSWORD, HOST, PORT)

    parser_vladimirkoncert.parse_events(website_all_events, base_url, model.__tablename__, model)

    table_size_after_pars = get_table_size(DB_NAME, model.__tablename__, USER, PASSWORD, HOST, PORT)
    logger_parser.info(f"events size before parsing - {table_size_before_pars}")
    logger_parser.info(f"events size after parsing - {table_size_after_pars}")


while True:
    logger_parser.info("Start")
    print('Parser has started!')

    try:
        clean_chrome_tmp()
        parse(URL_YAR, EventsYar)
        
        clean_chrome_tmp()
        parse(URL_KOSTROMA, EventsKostroma)

        clean_chrome_tmp()
        parse(URL_IVANOVO, EventsIvanovo)
        
        clean_chrome_tmp()
        parse(URL_VLADIMIR, EventsVladimir)
        
    except Exception as e:
        error_msg = f"PARSER CRASHED BY UNHANDLED ERROR: {e}, NOW WAITING {BREAK_TIME_SEC}"
        logger_parser.exception(error_msg)
        print(error_msg)

    time.sleep(BREAK_TIME_SEC)
