from conf.settings import (
    DB_NAME,
    USER,
    PASSWORD,
    HOST,
    PORT,
)

DB_URL = f'postgresql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DB_NAME}'
DB_ECHO = True
