from parsers.parsing_CCM import get_inf_all_events
from dotenv import load_dotenv, find_dotenv
import os

# Конфиденциальные данные
load_dotenv(find_dotenv()) # погрузка .env
USER = os.getenv('USER')
PASSWORD = os.getenv('PASSWORD')
HOST = os.getenv('HOST')
PORT = os.getenv('PORT')

website_all_events = 'https://vgso.ru/?menu=concert&group=704'
base_site_path = 'https://vgso.ru'

inf_dict = get_inf_all_events(website_all_events, base_site_path, 'events_ccm')