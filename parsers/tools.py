import math
import time
from functools import wraps
from pathlib import Path
import shutil

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options


# Функция получения интервала range для парсинга (согласно данному range будут раздваться индексы воркерам(ботам))
def get_parsing_indexes(start_ind, end_ind, count_bot):
    count_record = (end_ind - start_ind) + 1
    print(count_record)
    part = count_record / count_bot
    part = math.ceil(part)
    return range(start_ind, start_ind + part * (count_bot + 1), part)

# Очистка временной директории 
def clean_chrome_tmp():
    shutil.rmtree("/tmp/.com.google.*", ignore_errors=True)
    shutil.rmtree("/tmp/.org.chromium.*", ignore_errors=True)
    Path("/tmp/chromedriver.zip").unlink(missing_ok=True)

def create_driver():
    
    # Создаем опции
    chrome_options = Options()
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--headless=new')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-gpu')
    
    # КРИТИЧЕСКИ ВАЖНО: Явно указываем путь к Chrome
    chrome_options.binary_location = "/usr/bin/google-chrome"
    
    # Создаем сервис с автоматическим управлением ChromeDriver
    service = Service()
    
    # Создаем драйвер
    driver = webdriver.Chrome(
        service=service,
        options=chrome_options
    )
    return driver


# Функция декоратор замера времени выполнения функции
def log_time(logger, description=''):
    def inner(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start = time.time()
            logger.info(f'Start parsing {description} ({func.__name__})')
            result = func(*args, **kwargs)
            end = time.time()
            exec_time = round(end - start, 2)
            logger.info(f'Parsing time {description} ({func.__name__}): {exec_time}s')
            return result
        return wrapper
    return inner







