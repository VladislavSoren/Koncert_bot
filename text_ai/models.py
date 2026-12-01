"""Облачный клиент создаётся при первом запросе, а не при импорте."""

from functools import lru_cache


@lru_cache(maxsize=1)
def get_sdk():
    from yandex_cloud_ml_sdk import YCloudML
    from conf.settings import FOLDER_ID, AUTH_TOKEN_CLOUD

    if FOLDER_ID == "not passed" or AUTH_TOKEN_CLOUD == "not passed":
        raise ValueError("Не настроены учётные данные Yandex Cloud")
    return YCloudML(folder_id=FOLDER_ID, auth=AUTH_TOKEN_CLOUD)


class EmbeddingModel:
    def __init__(self, kind: str):
        self.kind = kind

    def run(self, text: str):
        return get_sdk().models.text_embeddings(self.kind).run(text)


model_query = EmbeddingModel("query")
model_doc = EmbeddingModel("doc")
