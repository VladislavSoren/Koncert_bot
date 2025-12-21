import re
from typing import List, Set

import pymorphy3
from scipy.spatial.distance import cdist
import numpy as np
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


class TextNormalizer:
    def __init__(self, max_query_length: int = 100, max_concert_length: int = 1000):
        self.morph = pymorphy3.MorphAnalyzer()
        self.max_query_length = max_query_length
        self.max_concert_length = max_concert_length
        
        # Стоп-слова в нижнем регистре
        self.stop_words: Set[str] = {
            'вот', 'это', 'как', 'так', 'и', 'в', 'над', 'к', 'до', 'не',
            'на', 'но', 'за', 'то', 'с', 'ли', 'а', 'во', 'от', 'со',
            'для', 'о', 'же', 'ну', 'вы', 'бы', 'что', 'кто', 'этот',
            'тот', 'они', 'она', 'оно', 'мы', 'вы', 'я', 'ты', 'мой'
        }
        
        # Символы, которые сохраняем
        self.preserved_symbols = {'-', '&', '+', '/'}
    
    def normalize_concert_text(self, text: str) -> str:
        return self._normalize(text, self.max_concert_length)
    
    def normalize_query(self, text: str) -> str:
        return self._normalize(text, self.max_query_length)
    
    def _normalize(self, text: str, max_length: int) -> str:
        if not text or not isinstance(text, str):
            return ""
        
        text = text.replace('\\n', ' ').replace('\\t', ' ').replace('\\r', ' ')
        text = ' '.join(text.split())

        # 0. Удаляем время: 19:30, 9:00 и т.д.
        text = re.sub(r'\b\d{1,2}:\d{1,2}\b', ' ', text)

        # 1. Разбиваем на слова с сохранением оригинального регистра
        words_original = re.findall(r'\S+', text)  # Сохраняем все не-пробельные последовательности
        
        processed_words: List[str] = []
        
        for word_orig in words_original:
            # 2. Очищаем слово от пунктуации (кроме preserved_symbols)
            # Удаляем: ! ? . , ; : " ' ( ) [ ] { } < > @ # $ % ^ * = ~ ` |
            word_clean = re.sub(f"[^\\w{re.escape(''.join(self.preserved_symbols))}]", '', word_orig)
            
            if not word_clean:
                continue
            
            # 3. Проверяем стоп-слова (в нижнем регистре)
            word_lower = word_clean.lower()
            if word_lower in self.stop_words:
                continue
            
            # 4. Определяем нужно ли лемматизировать
            final_word = self._process_word(word_clean, word_orig)
            if final_word:
                processed_words.append(final_word)
        
        # 5. Собираем результат
        result = ' '.join(processed_words)
        
        # 6. Обрезаем длину по границе слова
        if len(result) > max_length:
            truncated = result[:max_length]
            last_space = truncated.rfind(' ')
            if last_space > 0:
                result = truncated[:last_space]
        
        return result
    
    def _process_word(self, word_clean: str, word_original: str) -> str:
        word_lower = word_clean.lower()
        
        # Проверяем специальные случаи (не лемматизируем)
        if self._should_not_lemmarize(word_clean, word_original):
            # Но не возвращаем стоп-слова (они уже должны быть отфильтрованы)
            if word_lower not in self.stop_words:
                return word_clean
            return ""
        
        # Лемматизируем
        parsed = self.morph.parse(word_lower)[0]
        lemma = parsed.normal_form if parsed.normal_form else word_lower
        
        if word_original and word_original[0].isupper():
            return lemma.capitalize()
        
        return lemma

    def _should_not_lemmarize(self, word_clean: str, word_original: str) -> bool:
        word_lower = word_clean.lower()
        
        # 1. Слово начиналось с заглавной буквы → имя собственное
        if word_original and word_original[0].isupper():
            return True  # ВСЕ слова с заглавной не лемматизируем
        
        # 2. Содержит только латинские буквы (английское слово)
        if word_clean.isascii() and word_clean.replace('-', '').isalpha():
            return True
        
        # 3. Содержит preserved_symbols (кроме дефиса на концах)
        word_without_hyphens = word_clean.strip('-')
        if any(c in self.preserved_symbols for c in word_without_hyphens):
            return True
        
        # 4. Содержит цифры
        if any(c.isdigit() for c in word_clean):
            return True
        
        # 5. Очень короткие слова (1-2 символа) кроме русских
        if len(word_clean) <= 2 and not self._is_russian_word(word_lower):
            return True
        
        # 6. Является ли стоп-словом
        if word_lower in self.stop_words:
            return True
        
        return False
    
    def _looks_like_proper_name(self, word: str) -> bool:
        """Проверяет, похоже ли слово на имя собственное"""
        # Если есть заглавные внутри слова (например, "NoizeMC")
        if any(c.isupper() for c in word[1:]):
            return True
        
        # Если слово состоит из нескольких заглавных букв (например, "AC", "DC")
        if len(word) <= 3 and word.isupper():
            return True
        
        return False
    
    def _is_russian_word(self, word: str) -> bool:
        """Проверяет, содержит ли слово русские буквы"""
        russian_letters = 'абвгдеёжзийклмнопрстуфхцчшщъыьэюя'
        return any(c.lower() in russian_letters for c in word)

    @staticmethod
    def clean_place_text(text: str) -> str:
        """
        Очищает текст места от лишних переносов строк и нормализует пробелы.
        Сохраняет всю пунктуацию и оригинальное форматирование.
        
        Пример:
        '\\nАрт Холл\\n\\nг. Владимир, ул. Северная, 2А\\n\\n'
        → 'Арт Холл г. Владимир, ул. Северная, 2А'
        """
        if not text:
            return ""
        
        text = text.replace('\\n', ' ').replace('\\t', ' ').replace('\\r', ' ')
        text = ' '.join(text.split())

        # 1. Заменяем все whitespace-символы (переносы, табы) на обычные пробелы
        text = re.sub(r'[\n\r\t]+', ' ', text)
        
        # 2. Убираем множественные пробелы (2+ пробела подряд)
        text = re.sub(r' {2,}', ' ', text)
        
        # 3. Обрезаем пробелы по краям
        return text.strip()


text_normalizer = TextNormalizer()


@cache_result(ttl=600)
def top_closest_meaning_event(query, model):
    
    actual_events: List[EventsIvanovo | EventsVladimir] = get_actual_events(model)
    if not actual_events:
        return ["Нет актуальных событий"]

    events_with_embeddings = [
            event for event in actual_events 
            if event.api_embeddings is not None
        ]

    if not events_with_embeddings:
        return ["У событий нет эмбеддингов"]

    query_emb = embedding_engine.get_query_embedding(query)
    
    doc_embs = [emb.api_embeddings for emb in actual_events]

    dist = cdist([query_emb], doc_embs, metric="cosine")
    dist = np.nan_to_num(dist, nan=1.0)
    sim = 1 - dist
    
    top_indices = np.argsort(sim[0])[-10:][::-1]
    
    top_events: List[EventsIvanovo | EventsVladimir] = [actual_events[i] for i in top_indices]  

    return [
        {
            'names': event.names,
            'dates_day_mon': event.dates_day_mon,
            'times_events': event.times_events,
            'places': event.places,
            'urls_payments': event.urls_payments,
        }
        for event in top_events
    ]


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
