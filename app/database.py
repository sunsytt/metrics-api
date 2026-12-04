"""Conexión a MongoDB (o a una simulación en memoria para probar sin instalar nada)."""
from pymongo.collection import Collection

from app.config import Settings


def get_collection(settings: Settings) -> Collection:
    if settings.storage == "mongo":
        from pymongo import MongoClient

        client = MongoClient(settings.mongo_uri, serverSelectionTimeoutMS=5000)
    else:
        import mongomock

        client = mongomock.MongoClient()
    hits = client[settings.mongo_db]["hits"]
    hits.create_index([("blog_id", 1), ("day", 1)])
    hits.create_index([("blog_id", 1), ("path", 1)])
    return hits
