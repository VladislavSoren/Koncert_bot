from contextlib import contextmanager
import math
import time
from functools import wraps
from pathlib import Path
import shutil

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By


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


# Остановка закгрузки страницы
def stop_load_page(driver, logger):
    try:
        driver.execute_script("window.stop();")
        time.sleep(0.1)  # небольшая пауза после прерывания загрузки
    except Exception:
        logger.exception("Ошибка при попытке остановить загрузку страницы")


# Безопасное получение страницы с учётом ошибок и таймаутов
def get_page_safe(driver, url, logger, timeout=None, retries=3, retry_delay=2):
    
    if timeout:
        driver.set_page_load_timeout(timeout)

    for attempt in range(retries):
        try:
            
            # Выдерживаем паузу
            if attempt > 0:
                time.sleep(retry_delay * (2 ** attempt)) # backoff
            
            driver.get(url)
            return True
        
        except TimeoutException:
            stop_load_page(driver, logger)
            logger.warning(f"Ошибка по таймауту {attempt + 1}/{retries} для {url}")
        
        except Exception as e:
            logger.error(f"Фатальная ошибка {type(e).__name__} для {url}: {str(e)}")
            break

    return False


def safe_back(driver, website, logger, retries=3):
    for attempt in range(retries):
        try:
            driver.back()

            # Ждем загрузки главной страницы
            wait = WebDriverWait(driver, 10)
            wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
            return True
            
        except WebDriverException as e:
            if "tab crashed" in str(e) and attempt < retries - 1:
                logger.warning(f"Таб упал, попытка {attempt + 1}/{retries}")
                driver.quit()
                driver = create_driver()
                driver.get(website)
                continue
            else:
                logger.error(f"Не удалось вернуться назад: {str(e)}")
                return False
    return False

def find_and_clicked_success(
        driver, 
        selectors,
        timeout,
        logger
):
    for selector in selectors:
        try:
            element =  WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.XPATH, selector))
            )

            try:
                element.click()
                logger.debug(f"Successfully clicked with selector: {selector}")
                return True
            except:
                logger.debug(f"Click failed, trying next selector. Failed: {selector}")
                continue  

        except Exception as e:
            logger.debug(f"Selector not found: {selector} - {e}")
            continue
    
    return False   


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
    driver.set_page_load_timeout(300)
    return driver


@contextmanager
def driver_context():
    """Контекстный менеджер для управления закрытием драйвера"""
    driver = None
    try:
        driver = create_driver()
        yield driver
    finally:
        if driver:
            try:
                driver.quit()
            except:
                pass


def log_time(logger, description=''):
    """Декоратор замера времени выполнения функции"""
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
