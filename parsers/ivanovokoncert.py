import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from bs4 import BeautifulSoup

# Функция ПАРСИНГА самых ОЖИДАЕМЫХ мероприятий ИВАНОВО_КОНЦЕРТ
def get_expected_events(website):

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
    prod_payment_links = []
    prod_imgs = []
    prod_names = []
    prod_places = []
    url_addresses_events = []
    prod_descriptions = []
    prod_timedates = []
    prod_date_years = []

    try:
        driver.get(website)

        for count_events in range(1, 13):

            # Формируем путь к фрейму с данными
            XPATH = '/ html / body / div[4] / div[1] / div / div[3] / div[3] /' + ' ' + 'div[' + str(count_events) + ']' + ' / div[1] / a'

            # Ищем элементы по заданному пути
            find_site = driver.find_element(By.XPATH, value=XPATH)

            # Нажимаем на элемент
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
            prod_img = soup.find_all('img', class_='show-image')[0]['src']
            prod_name = soup.find_all('div', class_='header-cart')[0].text
            prod_place = soup.find_all('div', class_='place-cart')[0].text
            prod_timedate = soup.find_all('div', class_='date-entertem')[0].text
            prod_date_year = soup.find_all('div', class_='date-entertem')[0]['content']
            prod_description = soup.find_all('div', class_='decription-cart')[0].text


            # Аппендим данные
            prod_imgs.append(prod_img)
            prod_names.append(prod_name)
            prod_places.append(prod_place)
            prod_date_years.append(prod_date_year)
            prod_timedates.append(prod_timedate)
            prod_descriptions.append(prod_description)



    except Exception as e:
        print(e)

    finally:
        driver.close()
        driver.quit()
        driver_2.close()
        driver_2.quit()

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