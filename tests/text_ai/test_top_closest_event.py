from db.models import EventsVladimir
from unittest.mock import patch, Mock

from text_ai.tools import top_closest_meaning_event


class TestTopClosestMeaningEvent:
    
    def test_basic_similarity(self, mock_embedding_engine, mock_get_actual_events):
        """Базовый тест на схожесть (БЕЗ нормализации)"""

        query_emb = [0.0, 0.9, 0.1] + [0.0] * 253
        mock_embedding_engine.get_query_embedding.return_value = query_emb
        
        with patch('text_ai.tools.embedding_engine', mock_embedding_engine):
            events = top_closest_meaning_event.__wrapped__("запрос", EventsVladimir)
        
        closest_names = [event["names"] for event in events]
        expected_order = ["Событие 2", "Событие 4", "Событие 3", "Событие 1", "Событие 5"]
        assert closest_names == expected_order
    
    def test_exact_match(self, mock_embedding_engine, mock_get_actual_events):
        """Точное совпадение"""

        query_emb = [0.7, 0.7, 0.0] + [0.0] * 253
        mock_embedding_engine.get_query_embedding.return_value = query_emb

        with patch('text_ai.tools.embedding_engine', mock_embedding_engine):
            events = top_closest_meaning_event.__wrapped__("запрос", EventsVladimir)
        
        closest_names = [event["names"] for event in events]
        assert closest_names[0] == "Событие 4"
    
    def test_no_actual_events(self, mock_embedding_engine):
        """Нет актуальных событий"""

        with patch('text_ai.tools.get_actual_events') as mock_func:
            mock_func.return_value = []
            
            result = top_closest_meaning_event.__wrapped__("запрос", EventsVladimir)

            assert result == []
    
    def test_no_embeddings(self, mock_embedding_engine):
        """Нет эмбеддингов у событий"""

        events_without_emb = []
        for i in range(3):
            mock_event = Mock()
            mock_event.names = f"Событие {i+1}"
            mock_event.api_embeddings = None
            events_without_emb.append(mock_event)
        
        with patch('text_ai.tools.get_actual_events') as mock_func:
            mock_func.return_value = events_without_emb
            
            result = top_closest_meaning_event.__wrapped__("запрос", EventsVladimir)
            
            assert result == []
