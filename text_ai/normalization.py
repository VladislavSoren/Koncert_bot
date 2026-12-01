import re
from typing import List, Set

import pymorphy3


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

