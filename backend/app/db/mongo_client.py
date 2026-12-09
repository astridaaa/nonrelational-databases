from pymongo import MongoClient

from app import settings

DATABASE_NAME = "chessgraph"
MONGO_TIMEOUT_MILLISECONDS = 2000

mongo_client = MongoClient(
    settings.MONGO_URL,
    serverSelectionTimeoutMS=MONGO_TIMEOUT_MILLISECONDS,
    tz_aware=True,
)
database = mongo_client[DATABASE_NAME]
