from typing import Literal
from bs4 import BeautifulSoup
from parsers.parser_vladimirkoncert import get_inf_one_event_dict


class TestGetInfOneEvent:

    @staticmethod
    def test_complete_data(
        mock_soup_with_all_data: BeautifulSoup, 
        base_site_path: Literal['https://example.com'],
        mock_requests: None
    ):
        """Тест парсинга полных данных события"""
        # Выполнение
        result = get_inf_one_event_dict({}, mock_soup_with_all_data, base_site_path)
        
        # Проверка
        assert result['name'] == 'Название концерта'
        assert result['place'] == 'Концертный зал'
        assert result['img'] == 'https://example.com/images/concert.jpg'
        assert result['payment_link'] == 'https://example.com/tickets/123'
        assert result['date_day_mon'] == '25 декабря'
        assert result['time_event'] == '19:00'
        assert result['full_date'] == '2024-12-25'
        assert result['date_year'] == '2024'
        assert result['description'] == 'Описание мероприятия'


    @staticmethod
    def test_missing_data(
        mock_soup_missing_data, 
        base_site_path,
        mock_requests
    ):
        """Тест парсинга частично отсутствующих данных"""
        result = get_inf_one_event_dict({}, mock_soup_missing_data, base_site_path)
        
        assert result['name'] == 'Концерт без деталей'
        assert result['place'] == 'None'
        assert result['img'] == 'None'
        assert result['payment_link'] == 'None'
        assert result['description'] == 'None'
        assert result['date_day_mon'] == '26 декабря'
        assert result['time_event'] == '20:00'


    @staticmethod
    def test_empty_soup(
        mock_soup_empty, 
        base_site_path
    ):
        """Тест обработки пустых данных"""
        result = get_inf_one_event_dict({}, mock_soup_empty, base_site_path)
        
        # Все поля должны быть 'None'
        assert result['name'] == 'None'
        assert result['place'] == 'None'
        assert result['img'] == 'None'
        assert result['payment_link'] == 'None'
        assert result['date_day_mon'] == 'None'
        assert result['time_event'] == 'None'
        assert result['full_date'] == 'None'
        assert result['date_year'] == 'None'
        assert result['description'] == 'None'

    @staticmethod
    def test_broken_links(
        mock_soup_broken_links,
        base_site_path,
        mock_requests
    ):
        """Тест обработки битых ссылок"""
        result = get_inf_one_event_dict({}, mock_soup_broken_links, base_site_path)
        
        # Битые ссылки должны быть помечены как 'Bad'
        assert result['img'] == 'Bad'
        assert result['payment_link'] == 'Bad'
