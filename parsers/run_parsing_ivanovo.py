import asyncio
import math

from parsers.ivanovokoncert import get_inf_all_events, get_inf_expected_and_afish

from dotenv import load_dotenv, find_dotenv
import os

# Конфиденциальные данные
load_dotenv(find_dotenv()) # погрузка .env
USER = os.getenv('USER')
PASSWORD = os.getenv('PASSWORD')
HOST = os.getenv('HOST')
PORT = os.getenv('PORT')

website_all_events = 'https://ivanovokoncert.ru/shows'
base_site_path = 'https://ivanovokoncert.ru/'

get_inf_expected_and_afish(base_site_path, 'expected_events', 'afish_events')

stop_process = None
inf_dict = get_inf_all_events(website_all_events, base_site_path, 'events')

