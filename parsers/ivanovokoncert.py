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
    prod_date_numbers = []
    prod_date_months = []
    prod_date_times = []
    prod_date_full = []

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

            # Ищем элементы по заданному пути

            product_html = driver_2.find_elements(By.XPATH, value="/html/body/div[3]/div/div/div/div[3]")[0]

            # Получаем источник содержимого элемента (innerHTML - атрибут)
            product_html = product_html.get_attribute("innerHTML")

            # Получаем объект, представляющий собой вложенную структуру данных html
            soup = BeautifulSoup(product_html, 'html.parser')

            # Ищем требуемые элементы на странице
            prod_img = soup.find_all('img')[0]['src']
            prod_name = soup.find('h3').text
            prod_place = soup.find('p').text
            prod_date_number = soup.find_all('span')[9].text
            prod_date_month = soup.find_all('span')[10].text
            prod_date_time = soup.find_all('p')[9].text
            prod_date = soup.find_all('div')[9]['content']



            # Аппендим данные
            prod_imgs.append(prod_img)
            #prod_payment_links.append(prod_payment_link)
            prod_names.append(prod_name)
            prod_places.append(prod_place)
            prod_date_numbers.append(prod_date_number)
            prod_date_months.append(prod_date_month)
            prod_date_times.append(prod_date_time)
            prod_date_full.append(prod_date)





            # prod_ref = ":::ссылка:::" + soup.find_all('a')[0]['href']
            # prod_img = soup.find_all('img')[0]['src']
            # prod_name = soup.find('div', 'productItem__name').text
            # prod_style = soup.find('div', 'productItem__style').text
            # prod_tth = soup.find('div', 'productItem__tth').text
            # prod_descript = soup.find('div', 'productItem__description').text

            #driver_2.close()
            #driver_2.quit()

            # Пауза в 1 сек
            #WebDriverWait(driver_2, timeout=10)

            # Переключаемся на главную страницу
            driver.switch_to.default_content()

    except Exception as e:
        print(e)

    finally:
        driver.close()
        driver.quit()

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