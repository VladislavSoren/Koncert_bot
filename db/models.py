from sqlalchemy import create_engine, Column, BigInteger, BigInteger, String, Text, ForeignKey
from sqlalchemy.types import DateTime
from sqlalchemy import UniqueConstraint, Index
from sqlalchemy.orm import declarative_base
from sqlalchemy.dialects.postgresql import ARRAY, FLOAT

from sqlalchemy.dialects.postgresql import UUID
import uuid

# Конфиденциальные данные
from .config import DB_NAME, USER, PASSWORD, HOST, PORT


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

    new_engine = create_engine(f'postgresql://{user}:{password}@{host}:{port}/{name_BD}')
    return new_engine


engine = cr_eng(DB_NAME, USER, PASSWORD, HOST, PORT)

Base = declarative_base()


#######################
# Схема БД  koncert_bot
#######################

# Табель юзеров
class UsersVladimir(Base):
    __tablename__ = 'users_vladimir'

    id = Column(UUID(as_uuid=True), default=uuid.uuid4)
    user_id = Column(BigInteger, primary_key=True, nullable=False, )
    first_name = Column(Text, nullable=True)
    username = Column(Text, nullable=True)
    chat_id = Column(BigInteger, nullable=False, )
    reg_time = Column(DateTime, nullable=True)
    town = Column(Text, nullable=False)
    platform = Column(Text, nullable=False)

    __table_args__ = (
        UniqueConstraint("user_id", "username", name=f'Uniq_{__tablename__}'),
    )


# События ЦКМ
class EventsCcm(Base):
    __tablename__ = 'events_ccm'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    year = Column(Text, nullable=True)
    dates_year_mon_day = Column(Text, nullable=True)
    names = Column(Text, nullable=True)
    places = Column(Text, nullable=True)  # index=True
    descriptions = Column(Text, nullable=True)
    urls_images = Column(Text, nullable=True)
    urls_payments = Column(Text, nullable=True)
    indexes_events_on_site = Column(BigInteger, nullable=True)
    times_events = Column(Text, nullable=True)

    __table_args__ = (
        # PrimaryKeyConstraint('names'),
        UniqueConstraint("names", "dates_year_mon_day", name=f'Uniq_{__tablename__}'),
        # Index('my_index', "places"), # Index для ускорения поиска по базе
    )


# События Владимир
class EventsVladimir(Base):
    __tablename__ = 'events_vladimir'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    year = Column(String, nullable=True)
    dates_year_mon_day = Column(String, nullable=True)
    names = Column(String, nullable=True)
    dates_day_mon = Column(String, nullable=True)
    times_events = Column(String, nullable=True)
    places = Column(String, nullable=True) 
    descriptions = Column(Text, nullable=True)
    urls_images = Column(Text, nullable=True)
    urls_payments = Column(Text, nullable=True)
    indexes_events_on_site = Column(BigInteger, nullable=True)

    # Колонки для эмбеддингов
    api_embeddings = Column(ARRAY(FLOAT), nullable=True)
    local_embeddings = Column(ARRAY(FLOAT), nullable=True)

    __table_args__ = (
        UniqueConstraint("names", "dates_year_mon_day", name=f'Uniq_{__tablename__}'),
    )


# События Иваново
class EventsIvanovo(Base):
    __tablename__ = 'events_ivanovo'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    year = Column(String, nullable=True)
    dates_year_mon_day = Column(String, nullable=True)
    names = Column(String, nullable=True)
    dates_day_mon = Column(String, nullable=True)
    times_events = Column(String, nullable=True)
    places = Column(String, nullable=True) 
    descriptions = Column(Text, nullable=True)
    urls_images = Column(Text, nullable=True)
    urls_payments = Column(Text, nullable=True)
    indexes_events_on_site = Column(BigInteger, nullable=True)

    api_embeddings = Column(ARRAY(FLOAT), nullable=True)
    local_embeddings = Column(ARRAY(FLOAT), nullable=True)

    __table_args__ = (
        UniqueConstraint("names", "dates_year_mon_day", name=f'Uniq_{__tablename__}'),
    )


class EventsYar(Base):
    __tablename__ = 'events_yar'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    year = Column(String, nullable=True)
    dates_year_mon_day = Column(String, nullable=True)
    names = Column(String, nullable=True)
    dates_day_mon = Column(String, nullable=True)
    times_events = Column(String, nullable=True)
    places = Column(String, nullable=True) 
    descriptions = Column(Text, nullable=True)
    urls_images = Column(Text, nullable=True)
    urls_payments = Column(Text, nullable=True)
    indexes_events_on_site = Column(BigInteger, nullable=True)

    api_embeddings = Column(ARRAY(FLOAT), nullable=True)
    local_embeddings = Column(ARRAY(FLOAT), nullable=True)

    __table_args__ = (
        UniqueConstraint("names", "dates_year_mon_day", name=f'Uniq_{__tablename__}'),
    )


class EventsKostroma(Base):
    __tablename__ = 'events_kostroma'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    year = Column(String, nullable=True)
    dates_year_mon_day = Column(String, nullable=True)
    names = Column(String, nullable=True)
    dates_day_mon = Column(String, nullable=True)
    times_events = Column(String, nullable=True)
    places = Column(String, nullable=True) 
    descriptions = Column(Text, nullable=True)
    urls_images = Column(Text, nullable=True)
    urls_payments = Column(Text, nullable=True)
    indexes_events_on_site = Column(BigInteger, nullable=True)

    api_embeddings = Column(ARRAY(FLOAT), nullable=True)
    local_embeddings = Column(ARRAY(FLOAT), nullable=True)

    __table_args__ = (
        UniqueConstraint("names", "dates_year_mon_day", name=f'Uniq_{__tablename__}'),
    )


# Ождаемые события Владимир
class ExpectedEventsVladimir(Base):
    __tablename__ = 'expected_events_vladimir'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    names = Column(Text, nullable=True)
    dates_day_mon = Column(Text, nullable=False)

    __table_args__ = (
        UniqueConstraint("names", name=f'Uniq_{__tablename__}'),
    )


# Афиша Владимир
class AfishEventsVladimir(Base):
    __tablename__ = 'afish_events_vladimir'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    names = Column(Text, nullable=True)
    dates_day_mon = Column(Text, nullable=False)

    # Приходится добавлять __table_args__ тк переябывается названите столбца интекса (создаётся index)
    __table_args__ = (
        UniqueConstraint("names", name=f'Uniq_{__tablename__}'),
    )


# События ЦЕХ
class EventsBarZeh(Base):
    __tablename__ = 'events_bar_zeh'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    year = Column(Text, nullable=True)
    dates_year_mon_day = Column(Text, nullable=True)
    names = Column(Text, nullable=True)
    places = Column(Text, nullable=True)  # index=True
    descriptions = Column(Text, nullable=True)
    urls_images = Column(Text, nullable=True)
    urls_payments = Column(Text, nullable=True)
    indexes_events_on_site = Column(BigInteger, nullable=True)
    times_events = Column(Text, nullable=True)

    __table_args__ = (
        UniqueConstraint("names", "dates_year_mon_day", name=f'Uniq_{__tablename__}'),
    )


# События ЦЕХ ВК
class ЕventsVkBarZeh(Base):
    __tablename__ = 'events_vk_bar_zeh'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    year = Column(Text, nullable=True)
    dates_year_mon_day = Column(Text, nullable=True)
    names = Column(Text, nullable=True)
    places = Column(Text, nullable=True)  # index=True
    descriptions = Column(Text, nullable=True)
    urls_images = Column(Text, nullable=True)
    urls_payments = Column(Text, nullable=True)
    indexes_events_on_site = Column(BigInteger, nullable=True)
    times_events = Column(BigInteger, nullable=True)

    __table_args__ = (
        UniqueConstraint("names", "dates_year_mon_day", name=f'Uniq_{__tablename__}'),
    )


# Обратная связь
class FeedbacksBot(Base):
    __tablename__ = 'feedbacks_bot'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # index = Column(Text) # BigInteger???
    user_id = Column(Text, nullable=False, )
    review = Column(Text, nullable=True)
    rating = Column(Text, nullable=True)
    feedback_time = Column(Text, nullable=True)

    __table_args__ = (
        Index(f'index_{__tablename__}', "user_id"),  # Index для ускорения поиска по базе
    )


# Действия юзера
class UsersActions(Base):
    __tablename__ = 'users_actions'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(BigInteger, ForeignKey('users_vladimir.user_id'), nullable=False, )
    username = Column(Text, nullable=True)
    name_event = Column(Text, nullable=True)
    date_year_mon_day = Column(Text, nullable=True)
    action_time = Column(Text, nullable=False)
    platform = Column(Text, nullable=False)

    __table_args__ = (
        Index(f'index_{__tablename__}', "user_id"),  # Index для ускорения поиска по базе
    )
