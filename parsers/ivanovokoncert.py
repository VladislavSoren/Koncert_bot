import asyncio

# Подключаем потоки
from threading import Thread
import math

from dotenv import load_dotenv, find_dotenv
import os
import time
import re

from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By

import pandas as pd

from bs4 import BeautifulSoup
from selenium.webdriver.common.action_chains import ActionChains

from calendar_bot.DB_functions import drop_table, create_table, insert_table_to_DB
import logging
import datetime
import copy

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

    product_html = WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.XPATH, fullXpath))  # This is a dummy element
    )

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
        inf_dict['full_date'] = soup_obj.find_all('div', class_='date-entertem')[0]['content'][:10]
        date_y_m_d = datetime.datetime.strptime(inf_dict['full_date'], '%Y-%m-%d')
        inf_dict['date_year'] = str(date_y_m_d.year)
    except:
        inf_dict['full_date'] = 'None'
        inf_dict['date_year'] = 'None'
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


def get_parsing_indexes(start_ind, end_ind, count_bot):

    count_record = (end_ind - start_ind) + 1
    print(count_record)

    part = count_record / count_bot
    part = math.ceil(part)

    return range(start_ind, start_ind + part * (count_bot + 1), part)


# Функция получения драйвера по url страницы
def create_driver():
    # WEB_DRIVER_PATH = 'Drivers/geckodriver-v0.32.2-win-aarch64/geckodriver'  # Later in environment variable!
    WEB_DRIVER_PATH = 'Drivers/chromedriver/chromedriver'  # Later in environment variable!

    # options
    options = webdriver.ChromeOptions()
    options.headless = True

    driver = webdriver.Chrome(executable_path=WEB_DRIVER_PATH,
                                options=options)

    return driver


def get_inf_dict_event_from_page(website, base_site_path, bot_i, start_i, end_i, target_table_in_DB,
                                 stop_process = None):

    global_parsing_time = time.time()

    # Списки для записи в базу
    dates_year = []
    urls_payments = []
    urls_images = []
    names = []
    places = []
    descriptions = []
    dates_year_mon_day = []
    dates_day_mon = []
    times_events = []

    # Списки для записи исключений
    indexes_pages_except_not_inter = []
    indexes_pages_exception_click_inter = []
    indexes_pages_exception_no_elem = []
    indexes_good_pages = []

    # Создание основного и бдуждающего драйвера, конфигурирование основного
    time_pars_end = time.time()
    driver_main_copy = create_driver()
    driver_main_copy.get(website)
    driver_2 = create_driver()
    logging.info(f"Creation driver_main_copy+driver2 and conf driver_main_copy time in bot {bot_i}: {time.time() - time_pars_end}")

    # Производим парсинг постеров по выданным индексам для данного бота
    for number_of_event in range(start_i, end_i):

        print(f'___{number_of_event}___start')

        start_poster_pars_time = time.time()

        if (stop_process == bot_i) or (stop_process == 'stop_all'):
            print(f'!!!!!!!___b_{bot_i} ОСТАНОВЛЕН!!!')
            break

        # Формируем путь к фрейму с данными (из-за кривой разметки путей несколько)
        # /html/body/div[4]/div/div/div/div[3]/div/div[26]/div[2]/a
        XPATH_1 = f'/ html / body / div[4] / div / div / div / div[3] / div / div[{number_of_event}] / div[1] / a'
        XPATH_2 = f'/ html / body / div[4] / div / div / div / div[3] / div / div[{number_of_event}] / div[1] / div / a[1]'

        # Ищем элементы по заданному пути
        try:
            # find_site = driver_main_copy.find_element(By.XPATH, value=XPATH_1)
            wait = WebDriverWait(driver_main_copy, 10)
            find_site = wait.until(EC.element_to_be_clickable((By.XPATH, XPATH_1)))
        except:
            try:
                # find_site = driver_main_copy.find_element(By.XPATH, value=XPATH_2)
                wait = WebDriverWait(driver_main_copy, 10)
                find_site = wait.until(EC.element_to_be_clickable((By.XPATH, XPATH_2)))
            except Exception as e:
                print(e)
                if 'no such elemen' in e.msg:
                    indexes_pages_exception_no_elem.append(number_of_event)
                    logging.warning(f"{indexes_pages_exception_no_elem} : {e.msg}")
                    if len(indexes_pages_exception_no_elem) > 5:
                        break
                continue # К следующему постеру

        try:
            # Нажимаем на элемент
            find_site.click()
        except:
            try:
                # find_site = driver_main_copy.find_element(By.XPATH, value=XPATH_2) # Часто наблюдается сбой
                wait = WebDriverWait(driver_main_copy, 10)
                find_site = wait.until(EC.element_to_be_clickable((By.XPATH, XPATH_2)))
                find_site.click()
            except:
                logging.info(f'ПИЗДОС СО ССЫЛКОЙ в боте {bot_i} {number_of_event}')
                continue  # К следующему постеру

        # Открываем URL
        time_pars_end = time.time()

        driver_2.get(find_site.parent.current_url)
        driver_main_copy.execute_script("window.history.go(-1)")
        logging.info(f"Conf driver2 time in bot {bot_i}: {time.time() - time_pars_end}")


        try:
            # Ищем элементы по заданному пути
            product_html = WebDriverWait(driver_2, 10).until(
                EC.presence_of_element_located((By.XPATH, "/html/body/div[3]/div/div/div/div[3]"))  # This is a dummy element
            )
            # Получаем источник содержимого элемента (innerHTML - атрибут)
            product_html = product_html.get_attribute("innerHTML")
            # Получаем объект, представляющий собой вложенную структуру данных html
            soup = BeautifulSoup(product_html, 'html.parser')
            # Получаем словарь информации о конкретном событии
            inf_dict = get_inf_one_event_dict(soup, base_site_path)

            logging.info(f"Пост №{number_of_event} {inf_dict['name']} получен bot {bot_i}: {time.time() - time_pars_end}")

            print(f'___{number_of_event}___success')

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
            continue  # К следующему постеру

        # Аппендим данные
        dates_year.append(inf_dict['date_year'])
        dates_year_mon_day.append(inf_dict['full_date'])
        names.append(inf_dict['name'])
        dates_day_mon.append(inf_dict['date_day_mon'])
        times_events.append(inf_dict['time_event'])
        places.append(inf_dict['place'])
        descriptions.append(inf_dict['description'])
        urls_images.append(inf_dict['img'])
        urls_payments.append(inf_dict['payment_link'])
        indexes_good_pages.append(number_of_event)

        logging.info(f"One poster parsing time in bot {bot_i}: {time.time() - start_poster_pars_time}")

    time_pars_end = time.time()
    driver_2.close()
    driver_2.quit()
    driver_main_copy.close()
    driver_main_copy.quit()
    logging.info(f"Closing drivers time in bot {bot_i}: {time.time() - time_pars_end}")

    events_inf_table = pd.DataFrame(data={
        'dates_year' : dates_year,
        'dates_year_mon_day': dates_year_mon_day,
        'names': names,
        'dates_day_mon': dates_day_mon,
        'times_events': times_events,
        'places': places,
        'descriptions': descriptions,
        'urls_images': urls_images,
        'urls_payments': urls_payments,
        'indexes_events_on_site': indexes_good_pages,
    })

    time_pars_end = time.time()
    insert_table_to_DB('koncert_bot', target_table_in_DB, USER, PASSWORD, HOST, PORT, events_inf_table)
    logging.info(f"Saving data in BD time in bot {bot_i}: {time.time() - time_pars_end}")

    # Фиксируем полное время парсинга и занесения в БД
    logging.info(f"all parsing time in bot {bot_i}: {time.time() - global_parsing_time}")

    return inf_dict


# Функция ПАРСИНГА ВСЕХ событий ИВАНОВО_КОНЦЕРТ
def get_inf_all_events(website, base_site_path, target_table_in_DB):

    # Global time
    time_pars_global = time.time()

    time_pars_end = time.time()
    driver = create_driver()
    driver.get(website)
    logging.info(f"Creating and conf driver time : {time.time() - time_pars_end}")

    # Находим общее кол-во постеров на странице
    all_posters = WebDriverWait(driver, 60).until(
        EC.presence_of_element_located((By.XPATH, "/html/body/div[4]/div/div/div/div[3]/div"))  # This is a dummy element
    )

    all_posters_html = all_posters.get_attribute("innerHTML")
    all_posters_soup = BeautifulSoup(all_posters_html, 'html.parser')
    str_content = str(all_posters_soup)
    number_of_posters = len(re.findall(r'box one-fours', str_content))

    # Гиперпараметры для многопоточного парсинга
    count_of_bots = 3 #!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
    parsing_indexes = get_parsing_indexes(1, number_of_posters+1, count_of_bots)
    # parsing_indexes = get_parsing_indexes(20, 50, count_of_bots)

# Потоки
    # Формирование группы потоков
    Threads_VK = [Thread(target=get_inf_dict_event_from_page, args=(website, base_site_path,
                                                        bot_i,
                                                        parsing_indexes[bot_i],
                                                        parsing_indexes[bot_i + 1],
                                                        target_table_in_DB))
                  for bot_i in range(count_of_bots)
                  ]

    # .........Запускаем потоки (начинаем нормализацию).........
    for t in Threads_VK:
        t.start()

    # Проверяем живы ли потоки
    for t in Threads_VK:
        if t.is_alive():
            logging.info(f'Поток №{t} ALIVE')
        else:
            logging.info(f'Поток №{t} DEAD')

    # .................Ждём завершения всех потоков
    for t in Threads_VK:
        t.join()

    # .................Проверяем завершение всех потоков
    for t in Threads_VK:
        if t.is_alive():
            logging.info(f'Поток №{t} ALIVE')
        else:
            logging.info(f'Поток №{t} DEAD')


    # Закрываем драйвера
    time_pars_end = time.time()
    driver.close()
    driver.quit()
    logging.info(f"Closing driver time : {time.time() - time_pars_end}")

    logging.info(f"Parsing time global: {time.time() - time_pars_global}")

    return 'Ready'


def get_inf_expected_and_afish(website, expected_events, afish_events):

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
        drop_table('koncert_bot', expected_events, USER, PASSWORD, HOST, PORT)
        drop_table('koncert_bot', afish_events, USER, PASSWORD, HOST, PORT)
    except:
        pass
    finally:
        create_table('koncert_bot', expected_events, df_expected_events, USER, PASSWORD, HOST, PORT)
        create_table('koncert_bot', afish_events, df_afish_events, USER, PASSWORD, HOST, PORT)

    # t1 = get_table('koncert_bot', 'expected_events', USER, PASSWORD, HOST, PORT)
    # t2 = get_table('koncert_bot', 'afish_events', USER, PASSWORD, HOST, PORT)





























