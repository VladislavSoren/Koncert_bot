import pandas as pd
from sqlalchemy import (
    create_engine,
)
from sqlalchemy.exc import IntegrityError

from sqlalchemy.orm import (
    Session,
)

from db.db_config import DB_URL, DB_ECHO
from db.db_scheme import UsersVladimir

engine = create_engine(
    url=DB_URL,
    echo=DB_ECHO,
)

users_backup = pd.read_csv(
    'users_vladimir_202305221618.csv',
    index_col=False,
)


def add_user(
        session: Session,
        user_id,
        first_name,
        username,
        chat_id,
        reg_time,
        town,
        platform,

) -> UsersVladimir:
    user = UsersVladimir(
        user_id=user_id,
        first_name=first_name,
        username=username,
        chat_id=chat_id,
        reg_time=reg_time,
        town=town,
        platform=platform,
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
    return user


def migrate_users_in_db(session, users_backup):
    for index, row in users_backup.iterrows():
        add_user(
            session=session,
            user_id=row['user_id'],
            first_name=row['first_name'],
            username=row['username'],
            chat_id=row['chat_id'],
            reg_time=row['reg_time'],
            town=row['town'],
            platform=row['platform'],
        )


def main():
    with Session(engine) as session:
        migrate_users_in_db(session, users_backup)


if __name__ == "__main__":
    main()
