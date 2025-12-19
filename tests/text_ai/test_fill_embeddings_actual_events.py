from unittest.mock import Mock, patch

from text_ai.tools import fill_embeddings_actual_events


class TestFillEmbeddingsActualEvents:
    
    def test_empty_events_list(self, db_session):
        with patch('text_ai.tools.get_actual_events_with_session') as mock_get_events:
            mock_get_events.return_value = []
            
            fill_embeddings_actual_events(db_session)
    
    def test_skip_events_with_valid_embeddings(self, db_session):
        mock_event1 = Mock()
        mock_event1.id = 1
        mock_event1.api_embeddings = [0.1, 0.2, 0.3]  # Валидный - пропустить
        mock_event1.descriptions = "Описание 1"
        mock_event1.places = "Место 1"
        mock_event1.names = "Событие 1"
        
        mock_event2 = Mock()
        mock_event2.id = 2
        mock_event2.api_embeddings = [0.0, 0.0, 0.0]  # Все нули - обновить
        mock_event2.descriptions = "Описание 2"
        mock_event2.places = "Место 2"
        mock_event2.names = "Событие 2"
        
        mock_event3 = Mock()
        mock_event3.id = 3
        mock_event3.api_embeddings = None  # None - обновить
        mock_event3.descriptions = "Описание 3"
        mock_event3.places = "Место 3"
        mock_event3.names = "Событие 3"
        
        with patch('text_ai.tools.get_actual_events_with_session') as mock_get_events, \
            patch('text_ai.tools.embedding_engine') as mock_engine, \
            patch('text_ai.tools.text_normalizer') as mock_normalizer, \
            patch('text_ai.tools.time.sleep') as mock_sleep:
            
            mock_get_events.return_value = [mock_event1, mock_event2, mock_event3]
            
            # API возвращает вектор той же длины (3)
            mock_engine.get_doc_embedding.return_value = [0.9, 0.8, 0.7]
            
            mock_normalizer.normalize_concert_text.side_effect = lambda x: x
            mock_normalizer.clean_place_text.side_effect = lambda x: x
            
            fill_embeddings_actual_events(db_session)
            
            # Проверяем embeddings
            assert mock_event1.api_embeddings == [0.1, 0.2, 0.3]  # Не изменилось
            assert mock_event2.api_embeddings == [0.9, 0.8, 0.7]  # Обновилось
            assert mock_event3.api_embeddings == [0.9, 0.8, 0.7]  # Обновилось
            
            # Должно быть 2 вызова API
            assert mock_engine.get_doc_embedding.call_count == 2
    
    def test_api_error_handling(self, db_session):
        mock_event = Mock()
        mock_event.id = 1
        mock_event.api_embeddings = None
        mock_event.descriptions = "Описание"
        mock_event.places = "Место"
        mock_event.names = "Событие"
        
        with patch('text_ai.tools.get_actual_events_with_session') as mock_get_events, \
             patch('text_ai.tools.embedding_engine') as mock_engine, \
             patch('text_ai.tools.text_normalizer') as mock_normalizer:
            
            mock_get_events.return_value = [mock_event]
            mock_engine.get_doc_embedding.side_effect = Exception("API Error")
            
            mock_normalizer.normalize_concert_text.return_value = "текст"
            mock_normalizer.clean_place_text.return_value = "место"
            
            fill_embeddings_actual_events(db_session)
            
            # Embedding не обновился из-за ошибки
            assert mock_event.api_embeddings is None
