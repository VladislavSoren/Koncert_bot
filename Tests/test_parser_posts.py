import os
import pytest
import parser_vk_bar_zeh

# Конфиденциальные данные
from db_config import API_TOKEN, DB_NAME, USER, PASSWORD, HOST, PORT
from calendar_bot.DB_functions import get_table



# �������� �� DB �������� � �������
target_table_in_DB = 'events_vk_bar_zeh'
checking_posts_table = get_table(DB_NAME, target_table_in_DB, USER, PASSWORD, HOST, PORT)
checking_posts_table.drop('index', axis=1, inplace=True)
expected_list = checking_posts_table.to_dict('records')

checking_list = parser_vk_bar_zeh.get_posts_inf(2)
test_tuples_list = [(ex, ch) for ex, ch in zip(expected_list, checking_list)]

pass

@pytest.mark.parametrize("expected_table, checking_table",test_tuples_list)
def test_parser_vk_bar_zeh(expected_table, checking_table):
    assert expected_table == checking_table

