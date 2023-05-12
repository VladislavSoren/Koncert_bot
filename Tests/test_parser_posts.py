import os
import pytest
from dotenv import load_dotenv, find_dotenv
import parser_vk_bar_zeh

from calendar_bot.DB_functions import get_table


# # ���������������� ������
# load_dotenv(find_dotenv()) # �������� .env
# USER = os.getenv('USER')
# PASSWORD = os.getenv('PASSWORD')
# HOST = os.getenv('HOST')
# PORT = os.getenv('PORT')
#
# # �������� �� DB �������� � �������
# target_table_in_DB = 'events_vk_bar_zeh'
# checking_posts_table = get_table('koncert_bot', target_table_in_DB, USER, PASSWORD, HOST, PORT)
# checking_posts_table.drop('index', axis=1, inplace=True)
# expected_list = checking_posts_table.to_dict('records')

expected_list = [1, 2]

checking_list = parser_vk_bar_zeh.get_posts_inf(2)
test_tuples_list = [(ex, ch) for ex, ch in zip(expected_list, checking_list)]

pass

# @pytest.mark.parametrize("expected_table, checking_table",test_tuples_list)
# def test_parser_vk_bar_zeh(expected_table, checking_table):
#     assert expected_table == checking_table


@pytest.mark.parametrize("a, b, expected", [
    (10, 5, 2),
    (10, 5, 2),
    (10, 5, 2),
    (10, 5, 2),
 ]
                         )
def test_div(a, b, expected):
    assert expected == a/b

