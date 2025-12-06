from unittest.mock import patch

import pandas as pd

from db.models import EventsVladimir
from db.tools import get_new_rows, insert_new_rows
from text_ai.tools import add_embeddings


class TestGetNewRows:
    
    def test_one_new_row(self, test_engine, db_session, test_data):
        """Тест с реальным PostgreSQL контейнером"""
        
        df_in = pd.DataFrame(data={
            'dates_year' : ["None"],
            'dates_year_mon_day': ["9999-12-04"],
            'names': ["Новый 1"],
            'dates_day_mon': ["None"],
            'times_events': ["None"],
            'places': ["None"],
            'descriptions': ["None"],
            'urls_images': ["None"],
            'urls_payments': ["None"],
            'indexes_events_on_site': [1],
        })
        
        df_out = get_new_rows(test_engine, df_in)
        
        assert len(df_in) == len(df_out)
        assert df_in.reset_index(drop=True).equals(df_out.reset_index(drop=True))
        assert df_in.equals(df_out)

    def test_no_new_row(self, test_engine, db_session, test_data):

        df_in = pd.DataFrame(data={
            'dates_year' : ["None"],
            'dates_year_mon_day': ["9999-12-01"],
            'names': ["Существующий 1"],
            'dates_day_mon': ["None"],
            'times_events': ["None"],
            'places': ["None"],
            'descriptions': ["None"],
            'urls_images': ["None"],
            'urls_payments': ["None"],
            'indexes_events_on_site': [1],
        })

        df_out = get_new_rows(test_engine, df_in)

        print(df_out)

        assert df_out.empty

    def test_new_and_dubl(self, test_engine, db_session, test_data):

        df_in = pd.DataFrame(data={
            'dates_year' : ["None", "None", "None", "None"],
            'dates_year_mon_day': ["9999-12-04", "9999-12-01", "9999-12-04", "9999-12-02"],
            'names': ["Новый 1", "Существующий 1", "Новый 2", "Существующий 2"],
            'dates_day_mon': ["None", "None", "None", "None"],
            'times_events': ["None", "None", "None", "None"],
            'places': ["None", "None", "None", "None"],
            'descriptions': ["None", "None", "None", "None"],
            'urls_images': ["None", "None", "None", "None"],
            'urls_payments': ["None", "None", "None", "None"],
            'indexes_events_on_site': [1, 1, 1, 1],
        })

        expected = pd.DataFrame(data={
            'dates_year' : ["None", "None"],
            'dates_year_mon_day': ["9999-12-04","9999-12-04",],
            'names': ["Новый 1", "Новый 2",],
            'dates_day_mon': ["None", "None"],
            'times_events': ["None", "None"],
            'places': ["None", "None"],
            'descriptions': ["None", "None"],
            'urls_images': ["None", "None"],
            'urls_payments': ["None", "None"],
            'indexes_events_on_site': [1, 1],
        })
        df_out = get_new_rows(test_engine, df_in)

        assert len(expected) == len(df_out)
        assert expected.reset_index(drop=True).equals(df_out.reset_index(drop=True))


@patch('text_ai.tools.embedding_engine')
def test_add_embeddings(mock_embedding_engine, test_engine, db_session, test_data):

    mock_embedding_engine.get_doc_embedding.side_effect = lambda text: {
        "Новый 1 None li": [1.0] * 256,
        "Новый 2 None lo": [2.0] * 256
    }.get(text, [0.0] * 256)
    
    df_in = pd.DataFrame(data={
        'dates_year': ["None", "None"],
        'dates_year_mon_day': ["9999-12-04", "9999-12-04"],
        'names': ["Новый 1", "Новый 2"],
        'dates_day_mon': ["None", "None"],
        'times_events': ["None", "None"],
        'places': ["None", "None"],
        'descriptions': ["li", "lo"],
        'urls_images': ["None", "None"],
        'urls_payments': ["None", "None"],
        'indexes_events_on_site': [1, 1],
    })
    
    df_emb = add_embeddings(df_in)
    
    assert 'api_embeddings' in df_emb.columns
    assert len(df_emb['api_embeddings']) == 2
    
    assert df_emb['api_embeddings'].iloc[0] == [1.0] * 256
    assert df_emb['api_embeddings'].iloc[1] == [2.0] * 256

    assert mock_embedding_engine.get_doc_embedding.call_count == 2
    mock_embedding_engine.get_doc_embedding.assert_any_call("Новый 1 None li")
    mock_embedding_engine.get_doc_embedding.assert_any_call("Новый 2 None lo")


@patch('text_ai.tools.embedding_engine')
def test_insert_new_rows(mock_embedding_engine, test_engine, db_session, test_data):
    # Mock с учетом шаблона "{names} {places} {descriptions}"
    mock_embedding_engine.get_doc_embedding.side_effect = lambda text: {
        "Новый 1 None li": [1.0] * 256,  # names=Новый 1, places=None, descriptions=li
        "Новый 2 None lo": [2.0] * 256,
    }.get(text, [0.0] * 256)
    
    df_in = pd.DataFrame(data={
        'dates_year': ["None", "None"],
        'dates_year_mon_day': ["9999-12-04", "9999-12-04"],
        'names': ["Новый 1", "Новый 2"],
        'dates_day_mon': ["None", "None"],
        'times_events': ["None", "None"],
        'places': ["None", "None"],  # Строка "None"
        'descriptions': ["li", "lo"],
        'urls_images': ["None", "None"],
        'urls_payments': ["None", "None"],
        'indexes_events_on_site': [1, 1],
    })
    
    df_emb = add_embeddings(df_in)
    
    insert_new_rows(test_engine, df_emb)
    
    inserted_rows = db_session.query(EventsVladimir).filter(
        EventsVladimir.names.in_(["Новый 1", "Новый 2"])
    ).all()
    
    assert len(inserted_rows) == 2
    
    events_sorted = sorted(inserted_rows, key=lambda x: x.names)
    
    assert events_sorted[0].names == "Новый 1"
    assert events_sorted[0].api_embeddings == [1.0] * 256
    assert events_sorted[1].names == "Новый 2"
    assert events_sorted[1].api_embeddings == [2.0] * 256
    
    # Проверяем вызовы API
    assert mock_embedding_engine.get_doc_embedding.call_count == 2
    mock_embedding_engine.get_doc_embedding.assert_any_call("Новый 1 None li")
    mock_embedding_engine.get_doc_embedding.assert_any_call("Новый 2 None lo")


@patch('text_ai.tools.embedding_engine')
def test_all_cycle(mock_embedding_engine, test_engine, db_session, test_data):
    # Mock с учетом шаблона
    mock_embedding_engine.get_doc_embedding.side_effect = lambda text: {
        "Новый 3 None li": [1.0] * 256,  # names=Новый 3, places=None, descriptions=li
        "Новый 4 None lo": [2.0] * 256,
    }.get(text, [0.0] * 256)
    
    df_in = pd.DataFrame(data={
        'dates_year': ["None", "None"],
        'dates_year_mon_day': ["9999-12-04", "9999-12-05"],
        'names': ["Новый 3", "Новый 4"],
        'dates_day_mon': ["None", "None"],
        'times_events': ["None", "None"],
        'places': ["None", "None"],  # Строка "None"
        'descriptions': ["li", "lo"],
        'urls_images': ["None", "None"],
        'urls_payments': ["None", "None"],
        'indexes_events_on_site': [1, 1],
    })

    new_rows = get_new_rows(test_engine, df_in)
    new_rows = add_embeddings(new_rows)
    insert_new_rows(test_engine, new_rows)
    
    inserted_rows = db_session.query(EventsVladimir).filter(
        EventsVladimir.names.in_(["Новый 3", "Новый 4"])
    ).all()
    
    assert len(inserted_rows) == 2
    
    events_sorted = sorted(inserted_rows, key=lambda x: x.names)
    
    assert events_sorted[0].names == "Новый 3"
    assert events_sorted[0].dates_year_mon_day == "9999-12-04"
    assert events_sorted[0].api_embeddings == [1.0] * 256
    
    assert events_sorted[1].names == "Новый 4"
    assert events_sorted[1].dates_year_mon_day == "9999-12-05"
    assert events_sorted[1].api_embeddings == [2.0] * 256
    
    # Проверяем вызовы API
    assert mock_embedding_engine.get_doc_embedding.call_count == 2
    mock_embedding_engine.get_doc_embedding.assert_any_call("Новый 3 None li")
    mock_embedding_engine.get_doc_embedding.assert_any_call("Новый 4 None lo")
