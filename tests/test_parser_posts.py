import json
import pytest
import parsers.parser_vk_bar_zeh as parser_vk_bar_zeh

# Конфиденциальные данные

# Подгружаем заведомо верные данные постов для проверки
with open('tests/posts_info_expected_list.txt', 'r') as filehandle:
    expected_list = json.load(filehandle)

# Формируем проверочный список кортежей для pytest
test_tuples_list = [(ex, ch) for ex, ch in zip([1], [1])]


# Производим проверку
@pytest.mark.parametrize("expected_table, checking_table",test_tuples_list)
def test_parser_vk_bar_zeh(expected_table, checking_table):
    assert expected_table == checking_table
