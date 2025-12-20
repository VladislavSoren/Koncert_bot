import os

# Конфиденциальные данные
import configparser

def load(filepath: str) -> configparser.ConfigParser:
    config = configparser.ConfigParser()
    config.read(filepath)
    return config

config_file = os.environ.get('RESOURCES_INI_PATH', './conf/local.ini')
resources = load(config_file)

#####
# tg
#####
API_TOKEN = resources.get('tg', 'token', fallback="token")

#####
# db
#####
DB_NAME = resources.get('db', 'name', fallback="koncert")
USER = resources.get('db', 'user', fallback="koncert")
PASSWORD = resources.get('db', 'password', fallback="koncert")
HOST = resources.get('db', 'host', fallback="localhost")
PORT = resources.get('db', 'port', fallback="5432")

#########
# parser
#########
BREAK_TIME_SEC = int(resources.get('parser', 'break_time_sec', fallback=7200))
NUMBER_PARSER_THREADS = int(resources.get('parser', 'number_parser_threads', fallback=1))
URL_IVANOVO = resources.get('parser', 'url_ivanovo', fallback='https://ivanovokoncert.ru')
URL_VLADIMIR = resources.get('parser', 'url_vladimir', fallback='https://vladimirkoncert.ru')
URL_YAR = resources.get('parser', 'url_yar', fallback='https://yarkoncert.ru')
URL_KOSTROMA = resources.get('parser', 'url_kostroma', fallback='https://kostromakoncert.ru')
IVANOVO = 'Иваново'
VLADIMIR = 'Владимир'
YAR = 'Ярославль'
KOSTROMA = 'Кострома'

###############
# yandex_cloud
###############
FOLDER_ID = resources.get('yandex_cloud', 'folder_id', fallback="not passed")
AUTH_TOKEN_CLOUD = resources.get('yandex_cloud', 'auth', fallback="not passed")
