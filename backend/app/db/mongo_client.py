from datetime import datetime, timezone

from pymongo import MongoClient

from app import settings

DATABASE_NAME = "chessgraph"
MONGO_TIMEOUT_MILLISECONDS = 2000
MICROSECONDS_PER_MILLISECOND = 1000

mongo_client = MongoClient(
    settings.MONGO_URL,
    serverSelectionTimeoutMS=MONGO_TIMEOUT_MILLISECONDS,
    connectTimeoutMS=MONGO_TIMEOUT_MILLISECONDS,
    tz_aware=True,
)
database = mongo_client[DATABASE_NAME]


def get_time_as_stored_in_mongo() -> datetime:
    now = datetime.now(timezone.utc)
    whole_milliseconds = now.microsecond // MICROSECONDS_PER_MILLISECOND * MICROSECONDS_PER_MILLISECOND
    return now.replace(microsecond=whole_milliseconds)
