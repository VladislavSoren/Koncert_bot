from dotenv import load_dotenv, find_dotenv
import os
import time
import datetime
import pandas as pd

from selenium.webdriver.common.by import By
from bs4 import BeautifulSoup
import logging
from parsers.functions_secondary import create_driver, get_parsing_indexes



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



#######################################################################################################################
# Функция ПАРСИНГА ВСЕХ событий "ЦЕНТР КЛАССИЧЕСКОЙ МУЗЫКИ"
def get_inf_all_events(website, base_site_path, target_table_in_DB):

    # Global time
    time_pars_global = time.time()
    time_pars_end = time.time()
    driver = create_driver()
    driver.get(website)

    get_inf_dict_event_from_page(driver, base_site_path,  target_table_in_DB)

    # Закрываем драйвера
    time_pars_end = time.time()
    driver.close()
    driver.quit()

    logging.info(f"Closing driver time : {time.time() - time_pars_end}")
    logging.info(f"Parsing time global: {time.time() - time_pars_global}")

    return 'Ready'
#######################################################################################################################



#######################################################################################################################
# Функция получения ВСЕХ мероприятий и их перебора с занесением в БД
def get_inf_dict_event_from_page(driver, base_site_path, target_table_in_DB):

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


    products_html = driver.find_elements(By.XPATH, "/html/body/table/tbody/tr[3]/td/table/tbody/tr[2]/td[3]/table/tbody/tr/td/table/tbody")[0]
    products_html = products_html.find_elements(By.TAG_NAME, value="tr")
    prod_refs = []

    # Перебор элементов на странице где есть картинка и ссылка и формирование списка ссылок
    for number_of_event in products_html:
        try:
            product_html = number_of_event.get_attribute("innerHTML")
            soup = BeautifulSoup(product_html, 'html.parser')
            if soup.find_all('img')[0]['src'] and soup.find_all('a')[0]['href']:
                prod_refs.append(soup.find_all('a')[0]['href'])
        except:
            continue # К следующему элементу
        continue

    driver_2 = create_driver()

    # Перебор отсеянных элементов
    for prod_ref in prod_refs:
        # Формируем путь к страничке с мероприятием
        path_ref = base_site_path + prod_ref

        driver_2.get(path_ref)

        # Заходим на страничку
        try:
            product_html = driver_2.find_elements(By.CLASS_NAME, value='view_db_data')[0]
            # Получаем источник содержимого элемента (innerHTML - атрибут)
            product_html = product_html.get_attribute("innerHTML")
            # Получаем объект, представляющий собой вложенную структуру данных html
            soup = BeautifulSoup(product_html, 'html.parser')
            # Получаем словарь информации о конкретном событии
            inf_dict = get_inf_one_event_dict(soup, base_site_path)
        except Exception as e:
            print(e)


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

        #logging.info(f"One poster parsing time in bot {bot_i}: {time.time() - start_poster_pars_time}")

    time_pars_end = time.time()
    # Закрываем драйвера
    driver_2.close()
    driver_2.quit()

    # Формируем DataFrame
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
#    insert_table_to_DB('koncert_bot', target_table_in_DB, USER, PASSWORD, HOST, PORT, events_inf_table)

    return inf_dict
#######################################################################################################################



#######################################################################################################################
# Функция получения словаря информации о конкретном событии
def get_inf_one_event_dict(soup_obj, base_site_path):
    inf_dict = {}

    # Ищем требуемые элементы на странице
    try:
        prod_img = soup_obj.find_all('img')[0]['src']
        inf_dict['img'] = base_site_path + '/' + prod_img
    except:
        inf_dict['img'] = 'None'

    try:
        prod_name = soup_obj.find_all('p', class_='key')[0].text
        inf_dict['name'] = prod_name.replace("\n", "")
    except:
        inf_dict['name'] = 'None'

    try:
        inf_dict['place'] = soup_obj.find_all('p')[1].contents[3].text
    except:
        inf_dict['place'] = 'None'

    try:
        prod_timedate = soup_obj.find_all('p')[1].contents[0].text
        timedates_clean = [i for i in prod_timedate.split('\n') if i != '']
        inf_dict['date_day_mon'] = timedates_clean[0][:10]
        inf_dict['time_event'] = timedates_clean[0][11:]
    except:
        inf_dict['date_day_mon'] = 'None'
        inf_dict['time_event'] = 'None'

    try:
        inf_dict['full_date'] = soup_obj.find_all('p')[1].contents[0]
        date_y_m_d = datetime.datetime.strptime(inf_dict['full_date'], '%d-%m-%Y %H:%M')
        inf_dict['date_year'] = str(date_y_m_d.year)
    except:
        inf_dict['full_date'] = 'None'
        inf_dict['date_year'] = 'None'

    try:
        inf_dict['description'] = soup_obj.find_all('p')[1].contents[6].text
    except:
        inf_dict['description'] = 'None'

    try:
        prod_payment_link = soup_obj.find_all('a')[0]['href']
        inf_dict['payment_link'] = base_site_path + prod_payment_link
    except:
        inf_dict['payment_link'] = 'None'

    return inf_dict
#######################################################################################################################