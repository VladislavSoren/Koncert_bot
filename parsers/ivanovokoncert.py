from selenium import webdriver
from selenium.webdriver.common.by import By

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

    prod_imgs = []

    try:
        driver.get(website)

        for count_events in range(1, 13):
            XPATH = '// *[ @ id = "sobitiya"] / div / div[3] / div[3] /' + ' ' + 'div[' + str(count_events) + ']'
            product_html = driver.find_element(By.XPATH, value=XPATH)

            product_html = product_html.get_attribute("innerHTML")
            soup = BeautifulSoup(product_html, 'html.parser')

            prod_img = soup.find_all('img')[0]['src']

            prod_imgs.append(prod_img)

    except Exception as e:
        print(e)


    finally:
        driver.close()
        driver.quit()


    return prod_imgs