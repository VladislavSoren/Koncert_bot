from yandex_cloud_ml_sdk import YCloudML

from conf.settings import FOLDER_ID, AUTH_TOKEN_CLOUD


sdk = YCloudML(folder_id=FOLDER_ID, auth=AUTH_TOKEN_CLOUD)

model_query = sdk.models.text_embeddings("query")
model_doc = sdk.models.text_embeddings("doc")
