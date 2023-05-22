from dotenv import load_dotenv, find_dotenv
import os


# Конфиденциальные данные
load_dotenv(find_dotenv()) # погрузка .env
API_TOKEN = os.getenv('TG_ADMIN_TOKEN')
DB_NAME = os.getenv('DB_NAME')
USER = os.getenv('USER')
PASSWORD = os.getenv('PASSWORD')
HOST = os.getenv('HOST')
PORT = os.getenv('PORT')
