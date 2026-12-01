from text_ai.normalization import TextNormalizer
from text_ai.search import search_events
import re
from typing import List, Set

import pandas as pd
from sqlalchemy.orm import Session

from text_ai.models import model_query, model_doc
from text_ai.config import logger
from db.tools import (
    get_actual_events, 
    get_actual_events_with_session, 
    get_new_rows, 
    insert_new_rows,
)
from db.models import (
    EventsIvanovo,
    EventsVladimir,
)

from db.config import engine
from utils.cache import cache_result

import time


REQUEST_DELAY = 0.1  # 100ms между запросами (10 запросов/сек)
EMBEDDING_TEXT_TEMPLATE = "{names} {places} {descriptions}"


class EmbeddingEngine:

    def __init__(self, model_query, model_doc):
        self.model_query = model_query
        self.model_doc = model_doc

    def get_query_embedding(self, text):
        return self.model_query.run(text)

    def get_doc_embedding(self, text):
        return self.model_doc.run(text)


embedding_engine = EmbeddingEngine(model_query, model_doc)




text_normalizer = TextNormalizer()


@cache_result(ttl=600)
def top_closest_meaning_event(query, model):
    
    return search_events(
        query, get_actual_events(model), embedding_engine.get_query_embedding
    )


def add_embeddings(df: pd.DataFrame) -> pd.DataFrame:
    """
    Добавляет эмбеддинги для текстовых полей.
    Возвращает DataFrame с дополнительными колонками api_embeddings и local_embeddings.
    """
    df = df.copy()
    
    doc_api_embeddings_list = []
    doc_local_embeddings_list = []
    
    for i, (_, row) in enumerate(df.iterrows()):

        name = row['names'] if pd.notna(row['names']) else ""
        description = row['descriptions'] if pd.notna(row['descriptions']) else ""
        place = row['places'] if pd.notna(row['places']) else ""
        
        normalized_desc = text_normalizer.normalize_concert_text(description)
        normalized_place = text_normalizer.clean_place_text(place)
        
        text_for_embedding = EMBEDDING_TEXT_TEMPLATE.format(
            names=name,
            places=normalized_place,
            descriptions=normalized_desc
        ).strip()
        
        if not text_for_embedding:
            doc_api_embeddings_list.append([0.0] * 256)
            doc_local_embeddings_list.append([0.0] * 256)
            continue
        
        # Получаем эмбеддинг с задержкой между запросами
        try:
            embedding = embedding_engine.get_doc_embedding(text_for_embedding)
            
            if embedding:
                doc_api_embeddings_list.append(embedding)
            else:
                doc_api_embeddings_list.append([0.0] * 256)
                
        except Exception as e:
            logger.error(f"Ошибка получения эмбеддинга для строки {i}: {e}")
            doc_api_embeddings_list.append([0.0] * 256)
        
        doc_local_embeddings_list.append([0.0] * 256)
        
        # Задержка между запросами к API (кроме последней строки)
        if i < len(df) - 1:
            time.sleep(REQUEST_DELAY)
    
    df['api_embeddings'] = doc_api_embeddings_list
    df['local_embeddings'] = doc_local_embeddings_list
    
    return df


def fill_embeddings_actual_events(session: Session, model):
    """
    Заполняет эмбеддинги для актуальных событий.
    Использует переданную сессию для работы с БД.
    Гарантирует задержку 0.1 сек между запросами к API.
    """
    try:
        actual_events = get_actual_events_with_session(session, model)
        logger.info(f"Найдено {len(actual_events)} актуальных событий")
        
        updated_count = 0
        skipped_count = 0
        error_count = 0
        
        for i, event in enumerate(actual_events, 1):
            # Проверяем нужно ли заполнять эмбеддинг
            # None, пустой список или все нули
            needs_embedding = (
                not event.api_embeddings or
                all(v == 0 for v in event.api_embeddings)
            )
            
            if not needs_embedding:
                skipped_count += 1
                continue
            
            # Подготавливаем текст для эмбеддинга
            description = event.descriptions or ""
            normalized_desc = text_normalizer.normalize_concert_text(description)
            normalized_place = text_normalizer.clean_place_text(event.places)
            text_for_embedding = EMBEDDING_TEXT_TEMPLATE.format(
                names=event.names or "",
                places=normalized_place,
                descriptions=normalized_desc
            ).strip()

            if not text_for_embedding:
                logger.warning(f"Событие {event.id}: пустой текст для эмбеддинга")
                skipped_count += 1
                continue
            
            try:
                # Получаем эмбеддинг (API выбросит ошибку для пустого текста)
                embedding = embedding_engine.get_doc_embedding(text_for_embedding)
                
                # Если дошли сюда - эмбеддинг получен успешно
                event.api_embeddings = embedding
                updated_count += 1
                logger.debug(f"Обновлено событие {event.id}: {event.names}")
                
            except Exception as e:
                logger.error(f"Ошибка получения эмбеддинга для события {event.id}: {e}")
                error_count += 1
            
            # Фиксированная задержка 0.1 сек между всеми запросами
            if i < len(actual_events):  # Не ждем после последнего события
                time.sleep(REQUEST_DELAY)
        
        session.commit()
        
        logger.info(
            f"Завершено. Обновлено: {updated_count}, "
            f"Пропущено: {skipped_count}, Ошибок: {error_count}"
        )
        
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        session.rollback()
        raise


def insert_new_rows_with_embeddings(engine, df, model):
    df = get_new_rows(engine, df, model)
    df = add_embeddings(df)
    insert_new_rows(engine, df, model)


def initialize_service(model):
    """Инициализация сервиса при старте"""
    with Session(engine) as session:
        fill_embeddings_actual_events(session, model)
