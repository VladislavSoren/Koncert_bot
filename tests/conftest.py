import pytest
from unittest.mock import Mock
from bs4 import BeautifulSoup
import requests


@pytest.fixture
def mock_soup_with_all_data():
    """Mock BeautifulSoup с полными данными события"""
    html_content = """
    <div>
        <img src="/images/concert.jpg" class="show-image"/>
        <a href="/tickets/123" class="btn-zakaz">Купить билет</a>
        <div class="header-cart">Название концерта</div>
        <div class="place-cart">Концертный зал</div>
        <div class="date-entertem" content="2024-12-25T19:00">
            <p class="month"><span>25</span> <span>декабря</span></p>
            <p class="time-entertem">19:00</p>
        </div>
        <div class="decription-cart">Описание мероприятия</div>
    </div>
    """
    return BeautifulSoup(html_content, 'html.parser')


@pytest.fixture
def mock_soup_missing_data():
    """Mock BeautifulSoup с частично отсутствующими данными"""
    html_content = """
    <div>
        <!-- Нет изображения -->
        <!-- Нет кнопки покупки -->
        <div class="header-cart">Концерт без деталей</div>
        <!-- Нет места -->
        <div class="date-entertem" content="2024-12-25T19:00">
            <p class="month"><span>26</span> <span>декабря</span></p>
            <p class="time-entertem">20:00</p>
        </div>
        <!-- Нет описания -->
    </div>
    """
    return BeautifulSoup(html_content, 'html.parser')


@pytest.fixture
def mock_soup_empty():
    """Mock BeautifulSoup с пустыми данными"""
    html_content = "<div></div>"
    return BeautifulSoup(html_content, 'html.parser')


@pytest.fixture
def base_site_path():
    """Базовый путь сайта"""
    return "https://example.com"


@pytest.fixture(autouse=True)
def mock_requests(monkeypatch):
    """Mock для requests.head (проверка ссылок)"""

    def mock_head(url):
        
        mock_response = Mock()
        
        if "bad" in url:
            mock_response.status_code = 404
        else:
            mock_response.status_code = 200
        return mock_response
    
    # monkeypatch.setattr(requests, 'head', mock_head)
    monkeypatch.setattr('parsers.parser_vladimirkoncert.requests.head', mock_head)
    

@pytest.fixture
def mock_soup_broken_links():
    """Mock BeautifulSoup с битыми ссылками"""
    html_content = """
    <div>
        <img src="/images/bad.jpg" class="show-image"/>
        <a href="/tickets/bad" class="btn-zakaz">Битый билет</a>
        <div class="header-cart">Концерт с битыми ссылками</div>
        <div class="place-cart">Зал</div>
        <div class="date-entertem" content="2024-12-27T21:00">
            27 декабря<br/>21:00
        </div>
        <div class="decription-cart">Описание</div>
    </div>
    """
    return BeautifulSoup(html_content, 'html.parser')
