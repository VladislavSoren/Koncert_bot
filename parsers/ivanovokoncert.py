import asyncio

from dotenv import load_dotenv, find_dotenv
import os
import time

from selenium import webdriver
from selenium.webdriver.common.by import By

import pandas as pd

from bs4 import BeautifulSoup
from selenium.webdriver.common.action_chains import ActionChains

from calendar_bot.DB_functions import drop_table, create_table, insert_table_to_DB
import logging

# Конфиденциальные данные
load_dotenv(find_dotenv()) # погрузка .env
USER = os.getenv('USER')
PASSWORD = os.getenv('PASSWORD')
HOST = os.getenv('HOST')
PORT = os.getenv('PORT')

# Параметры логирования

logging.basicConfig(filename="py_log.log",
                    filemode="w",
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    level=logging.INFO)

# Функция получения имён и дат с главной афиши по fullXpath блока
def get_names_dates_main_page(driver, fullXpath):
    names_events = []
    dates_events = []

    product_html = driver.find_elements(By.XPATH, value=fullXpath)[0]
    product_html = product_html.get_attribute("innerHTML")
    soup_events = BeautifulSoup(product_html, 'html.parser')
    obj_names_events = soup_events.find_all('div', class_='title-text7')
    obj_dates_events = soup_events.find_all('h5', class_='date-index-shows')
    for obj_name_event, obj_date_events in zip(obj_names_events, obj_dates_events):
        names_events.append(obj_name_event.text)

        # Если дата начмнается с 0, то убираем его
        date_str = obj_date_events.text
        if date_str[0] == '0':
            date_str = date_str[1:]
        dates_events.append(date_str)
    return names_events, dates_events


# Функция получения словаря информации о конкретном событии
def get_inf_one_event_dict(soup_obj, base_site_path):
    inf_dict = {}

    # Ищем требуемые элементы на странице
    try:
        prod_img = soup_obj.find_all('img', class_='show-image')[0]['src']
        inf_dict['img'] = base_site_path + prod_img
    except:
        inf_dict['img'] = 'None'
    try:
        prod_name = soup_obj.find_all('div', class_='header-cart')[0].text
        inf_dict['name'] = prod_name.replace("\n", "")
    except:
        inf_dict['name'] = 'None'
    try:
        inf_dict['place'] = soup_obj.find_all('div', class_='place-cart')[0].text
    except:
        inf_dict['place'] = 'None'
    try:
        prod_timedate = soup_obj.find_all('div', class_='date-entertem')[0].text
        timedates_clean = [i for i in prod_timedate.split('\n') if i != '']
        inf_dict['date_day_mon'] = timedates_clean[0]
        inf_dict['time_event'] = timedates_clean[1]
    except:
        inf_dict['date_day_mon'] = 'None'
        inf_dict['time_event'] = 'None'
    try:
        inf_dict['full_date'] = soup_obj.find_all('div', class_='date-entertem')[0]['content']
    except:
        inf_dict['full_date'] = 'None'
    try:
        inf_dict['description'] = soup_obj.find_all('div', class_='decription-cart')[0].text
    except:
        inf_dict['description'] = 'None'
    try:
        prod_payment_link = soup_obj.find_all('a', class_='btn-zakaz')[0]['href']
        inf_dict['payment_link'] = base_site_path + prod_payment_link
    except:
        inf_dict['payment_link'] = 'None'

    return inf_dict


async def get_inf_dict_event_from_page(driver, driver_2, base_site_path, number_of_event):

    # Формируем путь к фрейму с данными
    XPATH = f'/ html / body / div[4] / div / div / div / div[3] / div / div[{number_of_event}] / div[1] / a'

    # Ищем элементы по заданному пути
    find_site = driver.find_element(By.XPATH, value=XPATH)

    try:
        # Нажимаем на элемент
        find_site.click()
    except:
        XPATH = f'/ html / body / div[4] / div / div / div / div[3] / div / div[{number_of_event}] / div[1] / div / a[1]'
        find_site = driver.find_element(By.XPATH, value=XPATH)
        find_site.click()

    # Открываем URL
    driver_2.get(find_site.parent.current_url)
    driver.execute_script("window.history.go(-1)")

    # Ищем элементы по заданному пути
    product_html = driver_2.find_elements(By.XPATH, value="/html/body/div[3]/div/div/div/div[3]")[0]
    # Получаем источник содержимого элемента (innerHTML - атрибут)
    product_html = product_html.get_attribute("innerHTML")
    # Получаем объект, представляющий собой вложенную структуру данных html
    soup = BeautifulSoup(product_html, 'html.parser')
    # Получаем словарь информации о конкретном событии
    inf_dict = get_inf_one_event_dict(soup, base_site_path)

    return inf_dict


# Функция ПАРСИНГА ВСЕХ событий ИВАНОВО_КОНЦЕРТ
async def get_inf_all_events(website, base_site_path, target_table_in_DB):

    start_time = time.time()

    WEB_DRIVER_PATH = 'Drivers/chromedriver/chromedriver'  # Later in environment variable!

    # options
    options = webdriver.ChromeOptions()
    options.headless = True

    # initialize Chrome WebDriver
    driver = webdriver.Chrome(executable_path=WEB_DRIVER_PATH,
                              options=options
                              )

    driver_2 = webdriver.Chrome(executable_path=WEB_DRIVER_PATH,
                              options=options
                              )


    # Для ХРАНЕНИЯ данных
    urls_payments = []
    urls_images = []
    names = []
    places = []
    descriptions = []
    dates_year_mon_day = []
    dates_day_mon = []
    times_events = []

    indexes_pages_except_not_inter = []
    indexes_pages_exception_click_inter = []
    indexes_pages_exception_no_elem = []
    indexes_good_pages = []

    # Конфигурируем драйвер
    driver.get(website)

    for number_of_event in range(150, 165):
        try:

            print(f'___{number_of_event}___')

            # Сбрасываем все состояния
            task = asyncio.create_task(get_inf_dict_event_from_page(driver, driver_2, base_site_path, number_of_event))
            inf_dict = await task

            # Аппендим данные
            dates_year_mon_day.append(inf_dict['full_date'])
            names.append(inf_dict['name'])
            dates_day_mon.append(inf_dict['date_day_mon'])
            times_events.append(inf_dict['time_event'])

            places.append(inf_dict['place'])
            descriptions.append(inf_dict['description'])

            urls_images.append(inf_dict['img'])
            urls_payments.append(inf_dict['payment_link'])
            indexes_good_pages.append(number_of_event)

            # Возможно нахер будет не нужен так как драйвер пересоздаётся, а на это затрачивается время
            time.sleep(1)

        except Exception as e:
            print(e)
            if 'element not interactable: element has zero size' in e.msg:
                indexes_pages_except_not_inter.append(number_of_event)
                logging.warning(f"{indexes_pages_except_not_inter} : {e.msg}")
            elif 'element click intercepted' in e.msg:
                indexes_pages_exception_click_inter.append(number_of_event)
                logging.warning(f"{indexes_pages_exception_click_inter} : {e.msg}")
            elif 'no such elemen' in e.msg:
                indexes_pages_exception_no_elem.append(number_of_event)
                logging.warning(f"{indexes_pages_exception_no_elem} : {e.msg}")
                if len(indexes_pages_exception_no_elem) > 5:
                    break

    # Закрываем драйвера
    driver.close()
    driver.quit()
    driver_2.close()
    driver_2.quit()

    events_inf_table = pd.DataFrame(data={
        'dates_year_mon_day': dates_year_mon_day,
        'names': names,
        'dates_day_mon' : dates_day_mon,
        'times_events' : times_events,
        'places': places,
        'descriptions': descriptions,
        'urls_images' : urls_images,
        'urls_payments': urls_payments,
        'indexes_events_on_site': indexes_good_pages,
    })

    time_pars_end = time.time()
    logging.info(f"Parsing time : {time_pars_end - start_time}")

    insert_table_to_DB('koncert_bot', target_table_in_DB, USER, PASSWORD, HOST, PORT, events_inf_table)
    logging.info(f"Saving time : {time.time() - time_pars_end}")

    return 'Ready'


def get_inf_expected_and_afish(website):

    WEB_DRIVER_PATH = 'Drivers/chromedriver/chromedriver'  # Later in environment variable!

    # options
    options = webdriver.ChromeOptions()
    options.headless = True

    # initialize Chrome WebDriver
    driver = webdriver.Chrome(executable_path=WEB_DRIVER_PATH,
                              options=options
                              )

    # Конфигурируем драйвер
    driver.get(website)

    # Формируем таблицы с информацией об ожидаемых и афишных событиях
    fullXpath_expected_events = "/html/body/div[4]/div[1]/div/div[3]/div[3]"
    names_expected_events, dates_expected_events = get_names_dates_main_page(driver,
                                                                             fullXpath_expected_events,)
    df_expected_events = pd.DataFrame(data={'names' : names_expected_events, 'dates_day_mon' : dates_expected_events})

    fullXpath_afish_events = "/html/body/div[4]/div[1]/div/div[3]/div[4]"
    names_afish_events, dates_afish_events = get_names_dates_main_page(driver,
                                                                       fullXpath_afish_events,)
    df_afish_events = pd.DataFrame(data={'names' : names_afish_events, 'dates_day_mon' : dates_afish_events})

    # Заносим информацию по всем блокам в БД
    try:
        drop_table('koncert_bot', 'expected_events', USER, PASSWORD, HOST, PORT)
        drop_table('koncert_bot', 'afish_events', USER, PASSWORD, HOST, PORT)
    except:
        pass
    finally:
        create_table('koncert_bot', 'expected_events', df_expected_events, USER, PASSWORD, HOST, PORT)
        create_table('koncert_bot', 'afish_events', df_afish_events, USER, PASSWORD, HOST, PORT)

    # t1 = get_table('koncert_bot', 'expected_events', USER, PASSWORD, HOST, PORT)
    # t2 = get_table('koncert_bot', 'afish_events', USER, PASSWORD, HOST, PORT)





























