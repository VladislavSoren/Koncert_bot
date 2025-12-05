from datetime import datetime
import warnings
import logging

import pandas as pd
import numpy as np
import uuid

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import psycopg2
from psycopg2 import OperationalError
from contextlib import closing

from db.models import EventsVladimir
from text_ai.tools import embedding_engine


warnings.filterwarnings('ignore')

def config_log():
    logging.basicConfig(level=logging.INFO, filename="calendar_bot/py_log.log", filemode="w",
                        format="%(asctime)s %(levelname)s %(message)s")

# Класс пользовательских исключений
class AuthError(Exception): pass


# Функция создания движка
def cr_eng(name_BD, user, password, host, port):
    '''
    inputs:
        name_BD - имя БД
        user - пользователь, создавший БД
        password - пароль пользователя
        port - порт

    outputs:
        engine - движок
    '''

    engine = create_engine(f'postgresql://{user}:{password}@{host}:{port}/{name_BD}')
    return engine


# Функция создания связи с БД
def create_connection(name_BD, user, password, host, port):
    '''
    inputs:
        name_BD - имя БД
        user - пользователь, создавший БД
        password - пароль пользователя
        host - хост
        port - порт

    outputs:
        engine - движок
    '''
    connection = None

    try:
        connection = psycopg2.connect(
            database=name_BD,
            user=user,
            password=password,
            host=host,
            port=port,
        )

        return connection

    except OperationalError as e:
        print(f"The error '{e}' occurred")


# Функция получения таблицы из базы в виде кортежей
def execute_read_query(connection, query):
    cursor = connection.cursor()
    result = None

    try:
        cursor.execute(query)
        result = cursor.fetchall()
        return result

    except OperationalError as e:
        print(f"The error '{e}' occurred")


# Функция занесения таблицы в БД
def create_table(name_BD, name_table, table, user, password, host, port):
    # создаём движок
    engine = cr_eng(name_BD, user, password, host, port)

    # устанавливаем соединение на время создания таблицы
    with engine.connect() as connection:
        table.to_sql(name_table, engine, index=True)  # создание таблицы с именем  test и содержимым data


# Функция получения таблицы из базы в виде пандас таблицы

def get_table(name_BD, name_table, user, password, host, port):
    connection = create_connection(name_BD, user, password, host, port)
    table = pd.io.sql.read_sql(f"SELECT * FROM {name_table}", connection)
    connection.close()
    return table


# Функция получения кол-ва строк таблицы
def get_table_size(name_BD, name_table, user, password, host, port):
    con = create_connection(name_BD, user, password, host, port)

    sql = f'SELECT count(*) FROM {name_table};'

    with closing(con) as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            for row in cursor:
                return row


# Функция получения названий столбцов таблицы
def get_col_names(name_BD, name_table, user, password, host, port):
    con = create_connection(name_BD, user, password, host, port)

    sql = f'''SELECT column_name FROM information_schema.columns WHERE table_name = '{name_table}' ORDER BY ordinal_position;'''

    names_list = []

    with closing(con) as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            for row in cursor:
                names_list.append(row[0])

    return names_list


# Функция удаления строк из БД по интервалу
def drop_inerval(name_BD, name_table, user, password, host, port, start_index, end_index):
	# Удаляем значения в таблице по индексам
	con = create_connection(name_BD, user, password, host, port)
	sql = f'DELETE FROM {name_table} WHERE index BETWEEN {start_index} AND {end_index};' # чем заполнять пустые значения?
	with closing(con) as conn:
		with conn.cursor() as cursor:
			cursor.execute(sql)
			# фиксируем изменеия *ВАЖНО!
			con.commit()


# Функция удаления строк из БД по имени
def drop_string_by_name(name_BD, name_table, user, password, host, port, name_colums, name_events):
	# Удаляем значения в таблице по индексам
	con = create_connection(name_BD, user, password, host, port)
	sql = f'''DELETE FROM {name_table} WHERE {name_colums} = '{name_events}';''' # чем заполнять пустые значения?
	with closing(con) as conn:
		with conn.cursor() as cursor:
			cursor.execute(sql)
			# фиксируем изменеия *ВАЖНО!
			con.commit()



# Функция удаления таблицы
def drop_table(name_BD, name_table, user, password, host, port):
    # создаём движок
    con = create_connection(name_BD, user, password, host, port)
    # формируем текст запроса
    sql = f'DROP TABLE IF EXISTS {name_table};'
    # Исполняем запрос
    with closing(con) as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            # фиксируем изменеия *ВАЖНО!
            con.commit()


# Функция обновления названий столбцов новой таблицы на актуальные из таблицы в БД
def check(names_old, names_new, df):
    df_new = df.copy()
    count = 0

    for name_n in names_new:
        for name_o in names_old:
            if name_n.strip().lower() == name_o.lower():
                df_new.rename(columns={name_n: name_o}, inplace=True)
                count += 1

    if len(names_new) == count:
        return df_new, True
    else:
        return df_new, False


# Функция присоединения новой таблицы к таблице в БД
def insert_target(name_BD, name_table, user, password, host, port, df_DB):
    
    df_DB = df_DB.copy()
    
    # assert df_DB.isna().sum().sum() == 0, 'Загружаемая в базу таблица содержит NaN!'
    if df_DB.isna().sum().sum() != 0:
        raise AuthError('Загружаемая в базу таблица содержит NaN!')

    # подключемся к БД
    con = create_connection(name_BD, user, password, host, port)

    # создаём курсор для взамодействия с базой
    with closing(con) as conn:
        with conn.cursor() as cursor:

            # получаем названия стобцов таблицы из базы! (исключаем колонку index!!!)
            col_names = get_col_names(name_BD, name_table, user, password, host, port)[1:]

            # Актуализируем названия столбцов новой таблицы (+ исключаем некоторые ошибки в названиях)
            names_new = list(df_DB.columns)
            df_DB = check(col_names, names_new, df_DB)[0]

            # ставим столбцы в том же порядке, что и в базе
            df_DB = df_DB[col_names]

            # получаем кол-во строк таблицы
            l1 = get_table_size(name_BD, name_table, user, password, host, port)[0]

            # получаем массив индексов для верного заполнения столбца INDEX
            indexes = np.arange(l1, l1 + len(df_DB), 1)

            # проходимся по всем строкам новой таблицы (которую надо загрузить в БД)
            for i, old_row in enumerate(df_DB.values):  #

                new_row = []
                for val in old_row:
                    if type(val) == pd._libs.tslibs.timestamps.Timestamp:
                        new_row.append(str(val))
                    else:
                        new_row.append(val)

                new_row = tuple(new_row)
                new_row = (indexes[i],) + new_row
                sql = f'INSERT INTO {name_table} VALUES {new_row};'

                try:
                    cursor.execute(sql)
                except Exception as e:
                    logging.exception(e)
                    logging.info(col_names)
                    logging.info(new_row)
                    print('!.............................!')
                    print(e)
                    print(i, '- индекс строки')
                    print(col_names, '- столбцы')
                    print(new_row, '- значения в строке')

                    break

                # фиксируем изменеия *ВАЖНО!
                #                con.commit()
                if i % 2000 == 0:
                    print("Records inserted successfully")
            con.commit()  # !!!


# Функция создания нового столбца
def add_column(name_BD, name_table, user, password, host, port, name_column):
    con = create_connection(name_BD, user, password, host, port)

    sql = f'ALTER TABLE {name_table} ADD COLUMN "{name_column}" text;'  # чем заполнять пустые значения?

    with closing(con) as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            # фиксируем изменеия *ВАЖНО!
            con.commit()


# Функция изменения ВСЕХ значений столбца
def update_values(name_BD, name_table, user, password, host, port, name_column, value):
    con = create_connection(name_BD, user, password, host, port)

    sql = f'UPDATE {name_table} SET "{name_column}" = {value};'

    #	print(sql)
    with closing(con) as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            # фиксируем изменеия *ВАЖНО!
            con.commit()


# Функция изменения ВСЕХ значений столбца
def update_user_platform(name_BD, name_table, user, password, host, port, user_id,  new_platform, ):
    con = create_connection(name_BD, user, password, host, port)

    sql = f'''UPDATE {name_table} SET "platform" = '{new_platform}' WHERE "user_id"={user_id} ;'''

    #	print(sql)
    with closing(con) as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            # фиксируем изменеия *ВАЖНО!
            con.commit()


# Функция получения строк по дате
def get_rows_by_date(name_BD, name_table, user, password, host, port, date, cols):
    connection = create_connection(name_BD, user, password, host, port)
    table = pd.io.sql.read_sql(f'''SELECT {cols} FROM {name_table} WHERE "dates_year_mon_day"='{date}' ''', connection)
    connection.close()
    return table


# Функция получения всех дат с событиями текущего месяца
def get_dates_with_events(name_BD, name_table, user, password, host, port, col_name, value):

    con = create_connection(name_BD, user, password, host, port)
    sql = f'''SELECT dates_year_mon_day FROM {name_table} WHERE {col_name} LIKE '{value}%';''' # чем заполнять пустые значения?
    rows = []
    with closing(con) as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            # фиксируем изменеия *ВАЖНО!
            for row in cursor:
                value = row[0]
                rows.append(value)
            return rows


# Функция получения всех дат с событиями текущего месяца
def get_row_by_name_and_date(name_BD, name_table, user, password, host, port, cols, name, date_day_mon):

    con = create_connection(name_BD, user, password, host, port)
    sql = f'''  SELECT {cols} 
                FROM {name_table} 
                WHERE "names"='{name}' AND "dates_day_mon"='{date_day_mon}';''' # чем заполнять пустые значения?

    rows = []
    with closing(con) as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            # фиксируем изменеия *ВАЖНО!
            for row in cursor:
                return row


# Функция получения всех дат будущих событий от текущей
def get_dates_with_future_events(name_BD, name_table, user, password, host, port, col_name, value):

    con = create_connection(name_BD, user, password, host, port)
    sql = f'''SELECT dates_year_mon_day FROM {name_table} WHERE {col_name} >= '{value}';''' # чем заполнять пустые значения?
    rows = []
    with closing(con) as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            # фиксируем изменеия *ВАЖНО!
            for row in cursor:
                value = row[0]
                rows.append(value)
            return rows



# Функция получения платформы юзера
def get_platform(name_BD, name_table, user, password, host, port, user_id):

    con = create_connection(name_BD, user, password, host, port)
    sql = f'''SELECT platform FROM {name_table} WHERE "user_id"={user_id};''' # чем заполнять пустые значения?

    with closing(con) as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            # фиксируем изменеия *ВАЖНО!
            for row in cursor:
                return row[0]


# Функция получения платформы юзера
def get_user_username(name_BD, name_table, user, password, host, port, user_id):

    con = create_connection(name_BD, user, password, host, port)
    sql = f'''SELECT username FROM {name_table} WHERE "user_id"={user_id};''' # чем заполнять пустые значения?

    with closing(con) as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            # фиксируем изменеия *ВАЖНО!
            for row in cursor:
                return row[0]



# Функция получения всех дат с событиями текущего месяца
def insert_row(name_BD, name_table, user, password, host, port, new_row):

    con = create_connection(name_BD, user, password, host, port)

    # получаем кол-во строк таблицы
    # start_index = get_table_size(name_BD, name_table, user, password, host, port)[0]
    new_row = tuple(new_row)
    new_row = (uuid.uuid4(),) + new_row
    sql = f'INSERT INTO {name_table} VALUES {new_row};'


    with closing(con) as conn:
        with conn.cursor() as cursor:
            try:
                cursor.execute(sql)
                recorded = True
            except Exception as e:
                con.commit()
                recorded = False
            # фиксируем изменеия *ВАЖНО!
            con.commit()

    return recorded


def insert_table_to_DB(name_BD, name_table, user, password, host, port, df_DB):
    df_DB = df_DB.copy()

    # assert df_DB.isna().sum().sum() == 0, 'Загружаемая в базу таблица содержит NaN!'
    if df_DB.isna().sum().sum() != 0:
        logging.exception('Загружаемая в базу таблица содержит NaN!')
        raise AuthError('Загружаемая в базу таблица содержит NaN!')

    # подключемся к БД
    con = create_connection(name_BD, user, password, host, port)

    # создаём курсор для взамодействия с базой
    with closing(con) as conn:
        with conn.cursor() as cursor:

            success_rec_count = 0
            # проходимся по всем строкам новой таблицы (которую надо загрузить в БД)
            for i, row in enumerate(df_DB.values):  #
                row = (uuid.uuid4(),) + tuple(row)
                sql = f'INSERT INTO {name_table} VALUES {row};'
                try:
                    cursor.execute(sql)
                    success_rec_count += 1
                    con.commit()
                except Exception as e:
                    con.commit()
            logging.info(f'Total successfully recorded: {success_rec_count}')
            con.commit()  # !!!


def get_new_rows(engine, df_new):
    """
    Возвращает DataFrame со строками, которых нет среди актуальных событий в БД.
    Проверка уникальности по полям: names, dates_year_mon_day
    """
    with Session(engine) as session:

        today_str = datetime.now().strftime("%Y-%m-%d")
        
        existing = session.query(
            EventsVladimir.names, 
            EventsVladimir.dates_year_mon_day
        ).filter(
            EventsVladimir.dates_year_mon_day >= today_str
        ).all()
        
        existing_set = {record for record in existing}
        
        def make_key(row):
            name = str(row['names']) if pd.notna(row['names']) else ''
            date = str(row['dates_year_mon_day']) if pd.notna(row['dates_year_mon_day']) else ''
            return (name, date)
        
        mask = df_new.apply(lambda row: make_key(row) not in existing_set, axis=1)
        new_df = df_new[mask].copy()
        
        return new_df


def add_embeddings(df):
    """
    Добавляет эмбеддинги для текстовых полей.
    Возвращает DataFrame с дополнительными колонками api_embeddings и local_embeddings.
    """
    df = df.copy()
    
    if 'descriptions' in df.columns:
        descriptions = df['descriptions'].fillna('').astype(str).tolist()
        
        doc_api_embeddings_list = [embedding_engine.get_doc_embedding(text) for text in descriptions]
        doc_local_embeddings_list = [[0.0] * 256 for _ in descriptions]

        df['api_embeddings'] = doc_api_embeddings_list
        df['local_embeddings'] = doc_local_embeddings_list

    return df


def insert_new_rows(engine, df):
    """
    Массовая вставка строк с эмбеддингами в БД через SQLAlchemy Core.
    """
    if df.empty:
        return
    
    records = df.to_dict('records')
    
    with engine.begin() as conn:
        conn.execute(
            EventsVladimir.__table__.insert(),
            records
        )


if __name__ == '__main__':
    config_log()
