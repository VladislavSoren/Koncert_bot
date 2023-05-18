import logging
import os
import time

from calendar_bot.DB_functions import create_table
from parser_bar_zeh import get_inf_all_events

from dotenv import load_dotenv, find_dotenv
import os

# Конфиденциальные данные
load_dotenv(find_dotenv()) # погрузка .env
USER = os.getenv('USER')
PASSWORD = os.getenv('PASSWORD')
HOST = os.getenv('HOST')
PORT = os.getenv('PORT')

# na etoy stranize vse meroprijatija (concert + party)
#website_all_events = 'https://бар-цех.рф/'
website_concert = 'https://бар-цех.рф/#!/tab/585516308-1'
website_party = 'https://бар-цех.рф/#!/tab/585516308-2'
# base_site_path = 'https://xn----7sbcs7c6af.xn--p1ai/'


# Путь к главной странице концертов со ВСЕМИ событиями
path_concert_main =  f'/ html / body / div[1] / div[9] / div / div'
# Путь к странице с событием концерта
path_concert_event = f'/ html / body / div[1] / div[9] / div / div'
# Путь к странице для покупки билета концерта
path_concert_ticket = f'/ html / body / div[1] / div[5] / div / div'

# Путь к главной странице вечеринки со ВСЕМИ событиями
path_party_main =  f'/ html / body / div[1] / div[10] / div / div'
# Путь к странице с событием вечеринки
path_party_event = f'/ html / body / div[1] / div[10] / div / div'
# Путь к странице для покупки билета вечеринки
path_party_ticket = f'/ html / body / div[1] / div[5] / div / div'

stop_process = None
#  stop_process 'stop_all'


while True:

    # Парсим основные события
    logging.info(f"Start parsing main events_bar_zeh")
    global_parsing_time = time.time()
    inf_dict_concert = get_inf_all_events(website_concert, 'events_bar_zeh', path_concert_main, path_concert_event,
                                          path_concert_ticket, )
    inf_dict_concert.to_excel('events_main_bar_zeh.xlsx', index=False)
    logging.info(f"Parsing time main events_bar_zeh : {time.time() - global_parsing_time}")


    # Парсим вечеринки
    logging.info(f"Start parsing party events_bar_zeh")
    global_parsing_time = time.time()
    inf_dict_party = get_inf_all_events(website_party,
                                        'events_bar_zeh',
                                        path_party_main,
                                        path_party_event,
                                        path_party_ticket,
                                        )

    inf_dict_party.to_excel('events_party_bar_zeh.xlsx', index=False)
    logging.info(f"Parsing time party events_bar_zeh : {time.time() - global_parsing_time}")

    time.sleep(3600)
# create_table('koncert_bot', 'events_bar_zeh', inf_dict_party, USER, PASSWORD, HOST, PORT)
