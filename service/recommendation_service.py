import logging

from fastapi import FastAPI
#from api_analytics.fastapi import Analytics
from contextlib import asynccontextmanager
from recommendations import Recommendations
import requests

features_store_url = "http://127.0.0.1:8010"
events_store_url = "http://127.0.0.1:8020" 

rec_store = Recommendations()

rec_store.load(
        "personal",
        "../candidates/final/final_recommendations_feat.parquet",
        columns=["user_id", "item_id", "rank"],
    )

rec_store.load(
    "default",
    "../top_recs.parquet",
    columns=["item_id", "rank"],
)

logger = logging.getLogger("uvicorn.error")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # код ниже (до yield) выполнится только один раз при запуске сервиса
    logger.info("Starting")
    yield
    # этот код выполнится только один раз при остановке сервиса
    logger.info("Stopping")
    
# создаём приложение FastAPI
app = FastAPI(title="recommendations", lifespan=lifespan)
#app.add_middleware(Analytics, api_key="http://127.0.0.1:8000/stat")  # Add middleware

@app.post("/recommendations")
async def recommendations(user_id: int, k: int = 100):
    """
    Возвращает список рекомендаций длиной k для пользователя user_id
    """

    recs = []
    print("user_id:", user_id)
        
    recs = rec_store.get(user_id=user_id, k=k)
    
    return {"recs": recs} 

@app.post("/recommendations_online")
async def recommendations_online(user_id: int, k: int = 100):
    """
    Возвращает список онлайн-рекомендаций длиной k для пользователя user_id
    """

    headers = {"Content-type": "application/json", "Accept": "text/plain"}

    # получаем последнее событие пользователя
    params = {"user_id": user_id, "k": 1}
    resp = requests.post(events_store_url + "/get", headers=headers, params=params)
    events = resp.json()
    events = events["events"]

    # получаем список похожих объектов
    if len(events) > 0:
        item_id = events[0]
        params = {"item_id": item_id, "k": k}
        resp = requests.post(features_store_url + "/similar_items", headers=headers, params=params)
        item_similar_items = resp.json()
        print("item_similar_items", item_similar_items)
        item_similar_items = item_similar_items["item_id_2"]
        print("item_similar_items", item_similar_items)
        recs = item_similar_items[:k]
    else:
        recs = []

    return {"recs": recs} 