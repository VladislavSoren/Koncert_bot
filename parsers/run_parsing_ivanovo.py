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


def get_parsing_indexes(start_ind, end_ind, count_bot):

    count_record = (end_ind - start_ind) + 1
    print(count_record)

    part = count_record / count_bot
    part = math.ceil(part)

    return range(start_ind, start_ind + part * (count_bot + 1), part)

count_of_bots = 4
parsing_indexes = get_parsing_indexes(1, 30, count_of_bots)
for i in range(count_of_bots):
    print(parsing_indexes[i], parsing_indexes[i+1])


pass

# # .................Инициализируем потоки.................
# # группа 0 для VK
# k = 0
# base = 'urls_BD.db'
# token_table = 'VK_tokens'
# source_table = 'VK_source'
# target_table = 'VK_target'
# count_of_bots = 2
# parsing_indexes = get_parsing_indexes(0, 10, count_of_bots)
#
# Threads_VK = []
# Threads_VK = [Thread(target=add_VK_ids_in_DB, args=(base,  token_table,
#                                             source_table, target_table,
#                                             10*k + i, 10*k + i, parsing_indexes[i], parsing_indexes[i+1]))
#                for i in range(count_of_bots)
#               ]


# while True:

stop_process = None
#  stop_process 'stop_all'
inf_dict = get_inf_all_events(website_all_events, base_site_path, 'events')


