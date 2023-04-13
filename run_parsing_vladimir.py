from ivanovokoncert import get_inf_all_events, get_inf_expected_and_afish
from dotenv import load_dotenv, find_dotenv
import os
import time

# Конфиденциальные данные
load_dotenv(find_dotenv()) # погрузка .env
USER = os.getenv('USER')
PASSWORD = os.getenv('PASSWORD')
HOST = os.getenv('HOST')
PORT = os.getenv('PORT')

website_all_events = 'https://vladimirkoncert.ru/shows'
base_site_path = 'https://vladimirkoncert.ru'

while True:

    print('Start_parsing_Vladimir')
    get_inf_expected_and_afish(base_site_path, 'expected_events_vladimir', 'afish_events_vladimir')
    # stop_process = None
    # inf_dict = get_inf_all_events(website_all_events, base_site_path, 'events_vladimir')
    print('Stop_parsing_Vladimir')

    print('Start_timeout')
    time.sleep(60)
    print('Stop_timeout')


