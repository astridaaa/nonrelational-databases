import logging
from datetime import datetime, timezone

from bson import ObjectId
from elasticsearch import ApiError, TransportError
from pymongo.errors import PyMongoError

from app import trace
from app.db.mongo_client import database
from app.db.search_client import search_client

EVENTS_INDEX = "events"
AGE_GROUP_NAMES = ["under_18", "18_24", "25_34", "35_plus"]
ADULT_AGE = 18
OLDEST_YOUNG_ADULT_AGE = 24
OLDEST_ADULT_AGE = 34

logger = logging.getLogger("uvicorn.error")


def find_age_group(birth_year: int, year: int) -> str:
    age = year - birth_year
    if age < ADULT_AGE:
        return "under_18"
    if age <= OLDEST_YOUNG_ADULT_AGE:
        return "18_24"
    if age <= OLDEST_ADULT_AGE:
        return "25_34"
    return "35_plus"


def find_user_age_group(user_id: str | None, year: int) -> str | None:
    if user_id is None:
        return None
    with trace.measure_database_call("mongo"):
        user = database.users.find_one({"_id": ObjectId(user_id)}, {"_id": False, "birth_year": True})
    if user is None or user.get("birth_year") is None:
        return None
    return find_age_group(user["birth_year"], year)


def build_event(
    event_type: str,
    user_id: str | None,
    age_group: str | None,
    target_type: str | None,
    target_id: str | None,
    time: datetime,
) -> dict:
    return {
        "time": time.isoformat(),
        "type": event_type,
        "user_id": user_id,
        "age_group": age_group,
        "target_type": target_type,
        "target_id": target_id,
    }


def record_event(event_type: str, user_id: str | None, target_type: str | None, target_id: str | None) -> None:
    now = datetime.now(timezone.utc)
    try:
        age_group = find_user_age_group(user_id, now.year)
        event = build_event(event_type, user_id, age_group, target_type, target_id, now)
        with trace.measure_database_call("elasticsearch"):
            search_client.index(index=EVENTS_INDEX, document=event)
    except (PyMongoError, ApiError, TransportError) as error:
        logger.error("Event %s was not recorded: %s", event_type, error)
