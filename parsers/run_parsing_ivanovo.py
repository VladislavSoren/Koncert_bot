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
base_site_path = 'https://ivanovokoncert.ru'

# get_inf_expected_and_afish(base_site_path)

def get_parsing_indexes(start_ind, end_ind, count_bot):

    count_record = (end_ind - start_ind) + 1
    print(count_record)

    part = count_record / count_bot
    part = math.ceil(part)

    return range(start_ind, start_ind + part * (count_bot + 1), part)

# count_of_bots = 4
# parsing_indexes = get_parsing_indexes(1, 30, count_of_bots)
# for i in range(count_of_bots):
#     print(parsing_indexes[i], parsing_indexes[i+1])
# pass

# while True:


stop_process = None
#  stop_process 'stop_all'
inf_dict = get_inf_all_events(website_all_events, base_site_path, 'events')


