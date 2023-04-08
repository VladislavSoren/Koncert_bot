import asyncio
import math

from parsers.bar_zeh import get_inf_all_events

from dotenv import load_dotenv, find_dotenv
import os

# Конфиденциальные данные
load_dotenv(find_dotenv()) # погрузка .env
USER = os.getenv('USER')
PASSWORD = os.getenv('PASSWORD')
HOST = os.getenv('HOST')
PORT = os.getenv('PORT')

website_all_events = 'https://xn----7sbcs7c6af.xn--p1ai/'
base_site_path = 'https://xn----7sbcs7c6af.xn--p1ai/'


stop_process = None
#  stop_process 'stop_all'
inf_dict = get_inf_all_events(website_all_events, base_site_path, 'unknown')


