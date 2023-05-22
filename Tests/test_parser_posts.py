import json
import pytest
import parser_vk_bar_zeh

# Конфиденциальные данные
from db_config import API_TOKEN, DB_NAME, USER, PASSWORD, HOST, PORT
from calendar_bot.DB_functions import get_table

# Парсим информацию постов, с текущим состоянием парсера
checking_list = parser_vk_bar_zeh.get_posts_inf(2)

# # Код для сохранения списка в файл через библу json
# with open('Tests/posts_info_expected_list.txt', 'w') as filehandle:
#     json.dump(checking_list, filehandle)

# Подгружаем заведомо верные данные постов для проверки
with open('Tests/posts_info_expected_list.txt', 'r') as filehandle:
    expected_list = json.load(filehandle)

# Формируем проверочный список кортежей для pytest
test_tuples_list = [(ex, ch) for ex, ch in zip(expected_list, checking_list)]


# Производим проверку
@pytest.mark.parametrize("expected_table, checking_table",test_tuples_list)
def test_parser_vk_bar_zeh(expected_table, checking_table):
    assert expected_table == checking_table



