import time
import datetime
import requests
from calendar_bot.DB_functions import get_dates_with_future_events, get_rows_by_date, drop_string_by_name
from db_config import API_TOKEN, DB_NAME, USER, PASSWORD, HOST, PORT


def delete_events_with_bad_urls():
    events_table_name = 'events_vladimir'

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

    cols = 'names, urls_images, urls_payments, times_events, dates_year_mon_day'
    # Получаем строки по датам
    for step, future_date_with_events in enumerate(future_dates_with_events):

        print(f'____{step}_____')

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
                    break

            # Проверяем ссылки оплаты что они начинаются на http
            if 'https' in index[1]['urls_payments']:
                # Проверяем полученную ссылку на палёность
                if (requests.head(index[1]['urls_payments']).status_code != 200):
                    # Удаляем строку
                    drop_string_by_name(DB_NAME, events_table_name, USER, PASSWORD, HOST, PORT, 'names',
                                        index[1]['names'])
                    break


def main():
    delete_events_with_bad_urls()


if __name__ == "__main__":
    while True:
        main()
        time.sleep(1800)
