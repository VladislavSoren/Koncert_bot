import os
import pytest
from dotenv import load_dotenv, find_dotenv
import parser_vk_bar_zeh

from calendar_bot.DB_functions import get_table


# Конфиденциальные данные
load_dotenv(find_dotenv()) # погрузка .env
USER = os.getenv('USER')
PASSWORD = os.getenv('PASSWORD')
HOST = os.getenv('HOST')
PORT = os.getenv('PORT')

# Получаем из DB табличку с данными
target_table_in_DB = 'events_vk_bar_zeh'
t1 = get_table('koncert_bot', target_table_in_DB, USER, PASSWORD, HOST, PORT)
t1.drop('index', axis=1, inplace=True)
t1 = t1.to_dict('records')[0]
@pytest.mark.parametrize("expected_table",[(t1)])


def test_parser_vk_bar_zeh(expected_table):
    assert expected_table == parser_vk_bar_zeh.get_posts_inf(2)[0]