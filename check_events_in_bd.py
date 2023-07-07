import time
import datetime
import requests
import logging
from calendar_bot.DB_functions import get_dates_with_future_events, get_rows_by_date, drop_string_by_name
from db_config import API_TOKEN, DB_NAME, USER, PASSWORD, HOST, PORT

# Параметры логирования
logging.basicConfig(filename="log_check_events.log",
                    filemode="w",
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    level=logging.INFO)

# Строка с таблицами
list_of_tables = 'events_bar_zeh ' \
                 'events_ccm ' \
                 'events_vladimir ' \

def delete_events_with_bad_urls(events_table_name):
    error = 'None'
    count_bad_urls = 0

    # Проверка на правильность имени таблицы в БД
    if events_table_name in list_of_tables.split():

        now = datetime.datetime.now()
        year = now.year
        month = now.month
        day = now.day
        curr_year_month_day = str(datetime.datetime(int(year), int(month), int(day), 1))[:10]

        # Получаем все даты будущих событий
        future_dates_with_events = get_dates_with_future_events(DB_NAME, events_table_name, USER, PASSWORD, HOST, PORT,
                                                                'dates_year_mon_day',
                                                                curr_year_month_day)
        future_dates_with_events = set(future_dates_with_events)
        count_future_events = len(future_dates_with_events)

        cols = 'names, urls_images, urls_payments, times_events, dates_year_mon_day'
        # Получаем строки по датам
        for step, future_date_with_events in enumerate(future_dates_with_events):

            evenst_for_date = get_rows_by_date(DB_NAME, events_table_name, USER, PASSWORD, HOST, PORT,
                                               future_date_with_events, cols)

            # перебираем события на день
            for index in evenst_for_date.iterrows():

                # Проверяем ссылки постеров что они начинаются на http
                if 'https' in index[1]['urls_images']:
                    # Проверяем полученную ссылку на палёность
                    if (requests.head(index[1]['urls_images']).status_code != 200):
                        # Удаляем строку
                        drop_string_by_name(DB_NAME, events_table_name, USER, PASSWORD, HOST, PORT, 'names',
                                            index[1]['names'])
                        count_bad_urls += 1
                        error = 'bad_urls_images'
                        name = index[1]['urls_payments'][44:]
                        logging.info(f'In table: {events_table_name} | Event: {name} | Error: {error}')
                        break

                # Проверяем ссылки оплаты что они начинаются на http
                if 'https' in index[1]['urls_payments']:
                    # Проверяем полученную ссылку на палёность
                    if (requests.head(index[1]['urls_payments']).status_code != 200):
                        # Удаляем строку
                        drop_string_by_name(DB_NAME, events_table_name, USER, PASSWORD, HOST, PORT, 'names',
                                            index[1]['names'])
                        count_bad_urls += 1
                        error = 'bad_urls_payments'
                        name = index[1]['urls_payments'][44:]
                        logging.info(f'In table: {events_table_name} | Event: {name} | Error: {error}')
                        break

    else:
        error = 'no_such_table'
        logging.info(f'In table: {events_table_name} | Error: {error}')

    if count_bad_urls != 0:
        logging.info(f'In table: {events_table_name} | Count_bad_urls: {count_bad_urls}')
        logging.info('________________________________________________')

    return events_table_name, count_future_events, count_bad_urls, error


def main():
    for event in list_of_tables.split():
        event_table_name, count_future_events, count, error = delete_events_with_bad_urls(event)


if __name__ == "__main__":
    while True:
        main()
        time.sleep(1800)
