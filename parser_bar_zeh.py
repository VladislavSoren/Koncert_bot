from dotenv import load_dotenv, find_dotenv
import os
import time
import re
import logging
import datetime

from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By

import pandas as pd

from bs4 import BeautifulSoup
from selenium.webdriver.common.action_chains import ActionChains

from calendar_bot.DB_functions import drop_table, create_table, insert_table_to_DB
# Конфиденциальные данные
from db_config import API_TOKEN, DB_NAME, USER, PASSWORD, HOST, PORT

from parsers.functions_secondary import create_driver, get_parsing_indexes

# Параметры логирования
logging.basicConfig(filename="py_log.log",
                    filemode="w",
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    level=logging.INFO)


#######################################################################################################################
# Функция получения словаря информации о конкретном событии
def get_inf_one_event_dict(soup_html_main_page,
                           soup_html_ticket_page,
                           ):
    inf_dict = {}

    # Получаем ссылку на изображение
    class_name = 'tn-atom__img t-img loaded'
    elements_list = soup_html_ticket_page.find_all('img', class_=class_name)
    if len(elements_list) != 0:
        inf_dict['img'] = elements_list[0]['data-original']
    else:
        class_name = 'tn-atom__img t-img'
        elements_list = soup_html_ticket_page.find_all('img', class_=class_name)
        if len(elements_list) != 0:
            inf_dict['img'] = elements_list[0]['data-original']
        else:
            class_name = 't165__img t-img loaded'
            elements_list = soup_html_ticket_page.find_all('img', class_=class_name)
            if len(elements_list) != 0:
                inf_dict['img'] = elements_list[0]['data-original']
            else:
                class_name = 't165__img t-img'
                elements_list = soup_html_ticket_page.find_all('img', class_=class_name)
                try:
                    inf_dict['img'] = elements_list[0]['data-original']
                except:
                    inf_dict['img'] = 'Bad'

    try:
        date_place_str = soup_html_main_page.find_all('div', class_='t-card__uptitle t-uptitle t-uptitle_xs')[0].text
        date_day_mon, place_name = date_place_str.split('//')
        date_day_mon = date_day_mon.replace(' ', '')[:5]
        place = place_name[:9]

        # Костыль. Размтетка страницы для вечеринок и концертов отличается
        try:
            name = soup_html_main_page.find_all('h2', class_='t-card__title t-name t-name_md')[0].text
        except:
            name = soup_html_main_page.find_all('h2', class_='t-card__title t-name t-name_xl')[0].text

        # Кoстыль
        year_now = '2023'

        # Приводим дату вида '07.04' к виду dates_year_mon_day '2023-04-07'
        date_day_mon_year_str = f'{date_day_mon}.{year_now}'
        date_y_m_d_time = datetime.datetime.strptime(date_day_mon_year_str, '%d.%m.%Y').date()
        date_y_m_d_str = str(date_y_m_d_time)

        # Выкидываем из имени грязь (вообще бы всем данным щели прочистить)
        name = re.sub(r'[^!?,._\w\- ]+', '', name)

        # Кладём подготовленные данные в словарь
        inf_dict['year'] = year_now
        inf_dict['date_year_mon_day'] = date_y_m_d_str
        inf_dict['name'] = name.strip()
        inf_dict['place'] = place.strip()

    except:
        inf_dict['name'] = 'None'
        inf_dict['place'] = 'None'
        inf_dict['date_year_mon_day'] = 'None'

    try:

        description = soup_html_ticket_page.find_all('div', class_='tn-atom')[-1].text
        description = re.sub(r'[^!?,._\w\- ]+', '', description)
        inf_dict['description'] = description

    except:
        inf_dict['description'] = 'None'

    # Получаем ссылку на покупку билета
    try:
        class_name = 'tn-atom'
        elements_list = soup_html_ticket_page.find_all('a', class_=class_name)
        if len(elements_list) != 0:
            inf_dict['payment_link'] = elements_list[0]['href']
        else:
            class_name = 't-btn t-btn_sm'
            elements_list = soup_html_ticket_page.find_all('a', class_=class_name)
            inf_dict['payment_link'] = elements_list[0]['href']
    # Xpath переёбан, то пробуем другой
    except IndexError:
        class_name = 'tn-atom'
        elements_list = soup_html_ticket_page.find_all('a', class_=class_name)
        if len(elements_list) != 0:
            inf_dict['payment_link'] = elements_list[0]['href']
        else:
            class_name = 'tn-atom js-click-zero-stat'
            elements_list = soup_html_ticket_page.find_all('a', class_=class_name)
            try:
                inf_dict['payment_link'] = elements_list[0]['href']
            except:
                inf_dict['payment_link'] = 'No'

    inf_dict['times_events'] = 'На сайте покупки билетов'

    return inf_dict
#######################################################################################################################



#######################################################################################################################
# Функция получения concert их перебора с занесением в БД
def get_inf_dict_event_from_page(website,
                                    number_of_posters,
                                    target_table_in_DB,
                                    path_main,
                                    path_event,
                                    path_ticket,
                                   ):

    global_parsing_time = time.time()

    # Списки для записи в базу
    dates_year = []
    dates_year_mon_day = []
    names = []
    places = []
    descriptions = []
    urls_payments = []
    urls_images = []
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
    logging.info(f"Creation driver_main_copy+driver2 and conf driver_main_copy time in bot: {time.time() - time_pars_end}")

    # Инициализируем счётчики
    number_of_event = 1
    count_live_posters = 0

    # Производим парсинг постеров по выданным индексам для данного бота
    while True:
    # for _ in range(0, 2):

        print(f'___{number_of_event}___start')

        start_poster_pars_time = time.time()

        # Формируем путь к фрейму с данными (из-за кривой разметки путей несколько)

        try:
            # Получаем html события с главной страницы
            XPATH_1 = path_main + f' / div[{number_of_event}]'
            wait = WebDriverWait(driver_main_copy, 10)
            find_site = wait.until(EC.element_to_be_clickable((By.XPATH, XPATH_1)))
            event_html = find_site.get_attribute("innerHTML")
            soup_html_main_page = BeautifulSoup(event_html, 'html.parser')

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
            else:
                logging.warning(f"Ошибка : НЕОПОЗНАННАЯ ХУЙНЯ: {e}")

            # Переходим к следующему постеру
            number_of_event += 1
            continue  # К следующему постеру

        find_site.click()

        # Конфигурируем драйвер под страницу на которую перешли по клику
        driver_2.get(find_site.parent.current_url)
        driver_main_copy.execute_script("window.history.go(-1)")
        logging.info(f"Conf driver2 time in bot : {time.time() - time_pars_end}")

        # Получаем фрагмет html с ссылкой на покупку билета
        product_html = WebDriverWait(driver_2, 10).until(
            EC.presence_of_element_located((By.XPATH, path_ticket)))
        product_html = product_html.get_attribute("innerHTML")
        soup_html_ticket_page = BeautifulSoup(product_html, 'html.parser')

        # Передаём в функцию объекты soup на базе полученных html
        inf_dict = get_inf_one_event_dict(soup_html_main_page, soup_html_ticket_page, )

        # Сообщаем об успешности парсинга
        logging.info(f"Пост №{number_of_event} {inf_dict['name']} получен bot: {time.time() - time_pars_end}")
        print(f'___{number_of_event}___success')

        # Переходим к следующему постеру и накручиваем счётчик "живости"
        number_of_event += 1
        count_live_posters += 1

        # Выдерживаем паузу
        time.sleep(1)

        # Складываем данные в списки для БД
        dates_year.append(inf_dict['year'])
        dates_year_mon_day.append(inf_dict['date_year_mon_day'])
        names.append(inf_dict['name'])
        places.append(inf_dict['place'])
        descriptions.append(inf_dict['description'])
        urls_images.append(inf_dict['img'])
        urls_payments.append(inf_dict['payment_link'])
        indexes_good_pages.append(number_of_event)
        times_events.append(inf_dict['times_events'])

        logging.info(f"One poster parsing time in bot : {time.time() - start_poster_pars_time}")

        # Условие выхода из парсинга (кол-во спаршенных живых == кол-ву найденных на странице)
        if count_live_posters == number_of_posters:
            break

    time_pars_end = time.time()
    driver_2.close()
    driver_2.quit()
    driver_main_copy.close()
    driver_main_copy.quit()
    logging.info(f"Closing drivers time in bot : {time.time() - time_pars_end}")

    events_inf_table = pd.DataFrame(data={
        'year' : dates_year,
        'dates_year_mon_day': dates_year_mon_day,
        'names': names,
        'places': places,
        'descriptions': descriptions,
        'urls_images': urls_images,
        'urls_payments': urls_payments,
        'indexes_events_on_site': indexes_good_pages,
        'times_events' : times_events,
    })

    time_pars_end = time.time()
    insert_table_to_DB(DB_NAME, target_table_in_DB, USER, PASSWORD, HOST, PORT, events_inf_table)
    logging.info(f"Saving data in BD time in bot : {time.time() - time_pars_end}")

    # Фиксируем полное время парсинга и занесения в БД
    logging.info(f"all parsing time in bot : {time.time() - global_parsing_time}")

    return events_inf_table
#######################################################################################################################



#######################################################################################################################
# Функция ПАРСИНГА ВСЕХ событий BAR-ZEH
def get_inf_all_events(website,
                        target_table_in_DB,
                        path_main,
                        path_event,
                        path_ticket):

    # Global time
    time_pars_global = time.time()

    time_pars_end = time.time()
    driver = create_driver()
    driver.get(website)
    logging.info(f"Creating and conf driver time : {time.time() - time_pars_end}")


    # Находим общее кол-во постеров на странице
    all_posters = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.XPATH, path_main))  # This is a dummy element
    )

    all_posters_html = all_posters.get_attribute("innerHTML")
    all_posters_soup = BeautifulSoup(all_posters_html, 'html.parser')
    str_content = str(all_posters_soup)
    number_of_posters = len(re.findall(r't-card__col', str_content))

    # Собираем информацию о событиях и кладём в базу
    events_inf_table = get_inf_dict_event_from_page(website, number_of_posters, target_table_in_DB, path_main, path_event, path_ticket)

    # Закрываем драйвера
    time_pars_end = time.time()
    driver.close()
    driver.quit()
    logging.info(f"Closing driver time : {time.time() - time_pars_end}")

    logging.info(f"Parsing time global: {time.time() - time_pars_global}")

    return events_inf_table
#######################################################################################################################




























