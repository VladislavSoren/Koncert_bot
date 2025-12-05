from sqlalchemy import create_engine

from conf.settings import (
    DB_NAME,
    USER,
    PASSWORD,
    HOST,
    PORT,
)

DB_URL = f'postgresql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DB_NAME}'
DB_ECHO = True

engine = create_engine(DB_URL)
