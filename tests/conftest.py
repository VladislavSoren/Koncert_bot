import pytest
from unittest.mock import Mock, patch
from bs4 import BeautifulSoup

import docker
import time
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
import atexit
import logging
import numpy as np

from db.models import EventsVladimir


logger = logging.getLogger(__name__)


class PostgresTestContainer:
    """Класс для управления тестовым PostgreSQL контейнером"""
    
    def __init__(self, image="postgres:13-alpine", port=5433):
        self.client = docker.from_env()
        self.image = image
        self.port = port
        self.container = None
        self.name = f"koncert-test-pg-{port}"
        
        # Параметры БД
        self.user = "test_user"
        self.password = "test_password"
        self.db_name = "test_db"
        self.url = f"postgresql://{self.user}:{self.password}@localhost:{port}/{self.db_name}"
    
    def start(self):
        """Запускает контейнер PostgreSQL"""
        # Удаляем старый контейнер если есть
        try:
            old = self.client.containers.get(self.name)
            old.remove(force=True)
            logger.info(f"Удалил старый контейнер {self.name}")
        except docker.errors.NotFound:
            pass
        
        # Запускаем новый контейнер
        logger.info(f"Запускаю PostgreSQL {self.image} на порту {self.port}")
        
        self.container = self.client.containers.run(
            image=self.image,
            name=self.name,
            environment={
                "POSTGRES_USER": self.user,
                "POSTGRES_PASSWORD": self.password,
                "POSTGRES_DB": self.db_name,
            },
            ports={"5432/tcp": self.port},
            detach=True,
            remove=True,  # Автоудаление при остановке
            tmpfs={"/var/lib/postgresql/data": ""},  # In-memory для скорости
            # healthcheck={  # Можно добавить healthcheck
            #     "test": ["CMD-SHELL", "pg_isready -U test_user"],
            #     "interval": 1000000000,  # 1 секунда в наносекундах
            #     "timeout": 3000000000,
            #     "retries": 5
            # }
        )
        
        # Ждём пока БД станет доступна
        self._wait_for_ready()
        logger.info(f"PostgreSQL готов на {self.url}")
        
        # Регистрируем остановку при выходе
        atexit.register(self.stop)
        
        return self.url
    
    def _wait_for_ready(self, timeout=30):
        """Ждёт пока PostgreSQL станет доступен"""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                # Проверяем статус контейнера
                self.container.reload()
                if self.container.status != "running":
                    time.sleep(0.5)
                    continue
                
                # Проверяем доступность БД
                temp_engine = create_engine(
                    f"postgresql://{self.user}:{self.password}@localhost:{self.port}/postgres"
                )
                with temp_engine.connect() as conn:
                    conn.execute(text("SELECT 1"))
                temp_engine.dispose()
                return True
                
            except Exception as e:
                if time.time() - start_time >= timeout:
                    self.stop()
                    raise TimeoutError(
                        f"PostgreSQL не запустился за {timeout} секунд. "
                        f"Последняя ошибка: {e}"
                    )
                time.sleep(1)
        
        self.stop()
        raise TimeoutError(f"PostgreSQL не запустился за {timeout} секунд")
    
    def stop(self):
        """Останавливает контейнер"""
        if self.container:
            logger.info(f"Останавливаю контейнер {self.name}")
            try:
                self.container.stop(timeout=10)
            except Exception as e:
                logger.warning(f"Ошибка при остановке контейнера: {e}")
            self.container = None
    
    def get_logs(self):
        """Возвращает логи контейнера"""
        if self.container:
            return self.container.logs().decode('utf-8')
        return ""


@pytest.fixture(scope="session")
def postgres_container():
    """Фикстура для тестового PostgreSQL контейнера"""
    container = PostgresTestContainer(port=5433)  # Можно передать другой порт
    
    # Запускаем контейнер
    url = container.start()
    
    yield container
    
    # Останавливаем (хотя atexit тоже вызовет)
    container.stop()


@pytest.fixture(scope="session")
def test_db_url(postgres_container):
    """URL тестовой БД"""
    return postgres_container.url


@pytest.fixture(scope="session")
def test_engine(test_db_url):
    """Engine для тестовой БД с созданием таблиц"""
    from db.models import Base
    
    engine = create_engine(
        test_db_url,
        echo=False,  # Включайте для отладки SQL
        pool_size=5,
        max_overflow=10
    )
    
    # Создаём таблицы
    Base.metadata.create_all(engine)
    logger.info("Таблицы созданы в тестовой БД")
    
    yield engine
    
    # Очистка
    Base.metadata.drop_all(engine)
    engine.dispose()
    logger.info("Тестовая БД очищена")


@pytest.fixture(scope="session")
def db_session(test_engine):
    """Сессия для тестов с автоматическим rollback"""
    Session = sessionmaker(bind=test_engine)
    session = Session()
    
    try:
        yield session
        session.commit()  # Коммит если тест прошёл успешно
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@pytest.fixture
def clean_db(db_session):
    """Очищает все таблицы перед тестом"""
    from db.models import Base
    
    # Удаляем данные из всех таблиц
    for table in reversed(Base.metadata.sorted_tables):
        db_session.execute(table.delete())
    db_session.commit()
    
    yield
    
    # Очистка после теста
    for table in reversed(Base.metadata.sorted_tables):
        db_session.execute(table.delete())
    db_session.commit()


@pytest.fixture(scope="session")
def test_data(db_session):
    """Общие тестовые данные для всех тестов"""
    events = [
        EventsVladimir(names="Существующий 1", dates_year_mon_day="9999-12-01", descriptions='cat'),
        EventsVladimir(names="Существующий 2", dates_year_mon_day="9999-12-02", descriptions='dog'),
    ]
    db_session.add_all(events)
    db_session.commit()
    return events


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


##########
# text_ai
##########
@pytest.fixture
def mock_events_with_embeddings():
    """Мок событий с эмбеддингами (БЕЗ нормализации)"""
    events = []
    
    bases = [
        [1.0] + [0.0] * 255,           # Событие 1
        [0.0, 1.0] + [0.0] * 254,      # Событие 2  
        [0.0, 0.0, 1.0] + [0.0] * 253, # Событие 3
        [0.7, 0.7, 0.0] + [0.0] * 253, # Событие 4
        [0.5, -0.5, 0.5] + [0.0] * 253,# Событие 5
    ]
    
    for i, base in enumerate(bases, 1):
        mock_event = Mock()
        mock_event.names = f"Событие {i}"
        mock_event.api_embeddings = base
        events.append(mock_event)
    
    return events


@pytest.fixture
def mock_embedding_engine():
    """Мок embedding engine"""
    mock = Mock()
    return mock


@pytest.fixture
def mock_get_actual_events(mock_events_with_embeddings):
    """Мок функции get_actual_events"""
    with patch('text_ai.tools.get_actual_events') as mock_func:
        mock_func.return_value = mock_events_with_embeddings
        yield mock_func


# @pytest.fixture
# def mock_logger():
#     """Фикстура для mock логгера"""
#     with patch('module.logger') as mock_logger:
#         yield mock_logger

# @pytest.fixture
# def mock_text_normalizer():
#     """Фикстура для mock нормализатора"""
#     with patch('module.text_normalizer') as mock_norm:
#         mock_norm.normalize_concert_text = Mock(return_value="normalized")
#         mock_norm.clean_place_text = Mock(return_value="cleaned")
#         yield mock_norm
