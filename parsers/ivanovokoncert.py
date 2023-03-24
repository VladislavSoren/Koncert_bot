import time

from selenium import webdriver
from selenium.webdriver.common.by import By

import pandas as pd

from bs4 import BeautifulSoup
from selenium.webdriver.common.action_chains import ActionChains


# Функция ПАРСИНГА ВСЕХ событий ИВАНОВО_КОНЦЕРТ
def get_inf_all_events(website):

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

    base_site_path = 'https://ivanovokoncert.ru'

    # Для ХРАНЕНИЯ данных
    prod_payment_links = []
    prod_imgs = []
    prod_names = []
    prod_places = []
    url_addresses_events = []
    prod_descriptions = []
    prod_timedates = []
    prod_date_years = []


    indexes_pages_except_not_inter = []
    indexes_pages_exception_click_inter = []
    indexes_pages_exception_no_elem = []
    indexes_good_pages = []

    driver.get(website)

    for count_events in range(1, 5):

        try:

            # Формируем путь к фрейму с данными
            XPATH = f'/ html / body / div[4] / div / div / div / div[3] / div / div[{count_events}] / div[1] / a'

            # Ищем элементы по заданному пути
            find_site = driver.find_element(By.XPATH, value=XPATH)


            try:
                # Нажимаем на элемент
                find_site.click()
            except:
                XPATH = f'/ html / body / div[4] / div / div / div / div[3] / div / div[{count_events}] / div[1] / div / a[1]'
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

            # Ищем требуемые элементы на странице

            try:
                prod_img = soup.find_all('img', class_='show-image')[0]['src']
                prod_img = base_site_path + prod_img
            except:
                prod_img = 'None'
            try:
                prod_name = soup.find_all('div', class_='header-cart')[0].text
            except:
                prod_name = 'None'
            try:
                prod_place = soup.find_all('div', class_='place-cart')[0].text
            except:
                prod_place = 'None'
            try:
                prod_timedate = soup.find_all('div', class_='date-entertem')[0].text
            except:
                prod_timedate = 'None'
            try:
                prod_date_year = soup.find_all('div', class_='date-entertem')[0]['content']
            except:
                prod_date_year = 'None'
            try:
                prod_description = soup.find_all('div', class_='decription-cart')[0].text
            except:
                prod_description = 'None'
            try:
                prod_payment_link = soup.find_all('a', class_='btn-zakaz')[0]['href']
                prod_payment_link = base_site_path + prod_payment_link
            except:
                prod_payment_link = 'None'


            # Аппендим данные
            prod_imgs.append(prod_img)
            prod_names.append(prod_name)
            prod_places.append(prod_place)
            prod_date_years.append(prod_date_year)
            prod_timedates.append(prod_timedate)
            prod_descriptions.append(prod_description)
            indexes_good_pages.append(count_events)
            prod_payment_links.append(prod_payment_link)

            time.sleep(1)
            print(count_events)

        except Exception as e:
            print(e)
            if 'element not interactable: element has zero size' in e.msg:
                indexes_pages_except_not_inter.append([count_events])
            elif 'element click intercepted' in e.msg:
                indexes_pages_exception_click_inter.append([count_events])
            elif 'no such elemen' in e.msg:
                indexes_pages_exception_no_elem.append([count_events])


#    [[161], [164], [166]]

# ЭКСКУРСИИ С ПРИВЛЕЧЕНИЕМ РЕДКИХ И ЦЕННЫХ ИЗДАНИЙ «ТАЙНЫ СТАРЫХ ФОЛИАНТОВ» : 160
# ИНТЕРАКТИВНОЕ ПРИКЛЮЧЕНИЕ КНИГОЛЮБОВ «ЛИТЕРАТУРНОЕ ДЖУМАНДЖИ» : 163
# ПОЗНАВАТЕЛЬНАЯ ИГРА «ЗНАТЬ, ЧТОБЫ ПОМНИТЬ» : 162
# ЭКСКУРСИЯ ПО УСАДЬБЕ С.Н. ПОЛУШИНА : 161
# ЦИКЛ ДИСКУССИОННЫХ ЗАНЯТИЙ «СОВЕТСКАЯ КУЛЬТУРА» : 164
# ИГРОВОЙ КВЕСТ «СВОИ ЛЮДИ» ОСТРОВСКОГО» : 166
# ЦИКЛ ЗАНЯТИЙ «СОВЕТСКАЯ КУЛЬТУРА» (Ч. 2 – «СОВЕТСКИЙ КИНЕМАТОГРАФ») : 165



    driver.close()
    driver.quit()
    driver_2.close()
    driver_2.quit()


    events_inf_table = pd.DataFrame(data={
        'id' : indexes_good_pages,
        'prod_imgs' : prod_imgs,
        'prod_names': prod_names,
        'prod_places': prod_places,
        'prod_date_years': prod_date_years,
        'prod_timedates': prod_timedates,
        'prod_descriptions': prod_descriptions,
        'indexes_good_pages': indexes_good_pages,
        'prod_payment_links': prod_payment_links,
    })

    writer = pd.ExcelWriter(r'events_inf_table.xlsx', engine='xlsxwriter', options={'strings_to_urls': False})
    events_inf_table.to_excel(writer, index=False)
    writer.close()

    return prod_imgs




# Функция ПАРСИНГА АФИШИ мероприятий ИВАНОВО_КОНЦЕРТ
# def get_poster_events(website):
#
#     WEB_DRIVER_PATH = 'Drivers/chromedriver/chromedriver'  # Later in environment variable!
#
#      # options
#      options = webdriver.ChromeOptions()
#      options.headless = True
#
#      # initialize Chrome WebDriver
#      driver = webdriver.Chrome(executable_path=WEB_DRIVER_PATH,
#                                options=options
#                                )
#     # Счетчкик
#     count_events_poster = 0