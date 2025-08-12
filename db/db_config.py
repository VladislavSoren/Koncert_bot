import os

# Конфиденциальные данные
import configparser
import os

def load(filepath: str) -> configparser.ConfigParser:
    config = configparser.ConfigParser()
    config.read(filepath)
    return config

config_file = os.environ.get('RESOURCES_INI_PATH', './conf/local.ini')
resources = load(config_file)

API_TOKEN = resources.get('tg', 'token', fallback="token")
DB_NAME = resources.get('db', 'name', fallback="koncert")
USER = resources.get('db', 'user', fallback="koncert")
PASSWORD = resources.get('db', 'password', fallback="koncert")
HOST = resources.get('db', 'host', fallback="localhost")
PORT = resources.get('db', 'port', fallback="5432")
DB_PORT_OUT = resources.get('db', 'port_out', fallback="5432")
DB_URL = f'postgresql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DB_NAME}'
DB_ECHO = True
