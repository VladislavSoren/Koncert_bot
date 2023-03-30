import asyncio

from parsers.ivanovokoncert import get_inf_all_events, get_inf_expected_and_afish

from dotenv import load_dotenv, find_dotenv
import os

# Конфиденциальные данные
load_dotenv(find_dotenv()) # погрузка .env
USER = os.getenv('USER')
PASSWORD = os.getenv('PASSWORD')
HOST = os.getenv('HOST')
PORT = os.getenv('PORT')

website_all_events = 'https://ivanovokoncert.ru/shows'
base_site_path = 'https://ivanovokoncert.ru'

async def run_pars():
    while True:

        #ТУТ ВЫПОЛНЯЙ ЛЮБЫЕ ДЕЙСТВИЯ, КОТОРЫЕ БУДУТ ПОВТОРЯТСЯ В ЗАДАНОМ ИНТЕРВАЛЕ (интервал ниже)
        task = asyncio.create_task(get_inf_all_events(website_all_events, base_site_path, 'events'))
        inf_dict = await task


# to run the above function we'll
# use Event Loops these are low
# level functions to run async functions
loop = asyncio.get_event_loop()
loop.run_until_complete(run_pars())
loop.close()

