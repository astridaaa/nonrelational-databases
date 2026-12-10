from bson import ObjectId
from fastapi import HTTPException
from pymongo import ASCENDING

from app import trace
from app.db.mongo_client import database, get_time_as_stored_in_mongo

GAME_DATABASE_FIELDS = ["name", "source", "owner_id", "status", "games_count", "created_at"]


def build_game_database(document: dict) -> dict:
    return {
        "id": document["_id"],
        "name": document["name"],
        "source": document["source"],
        "owner_id": document.get("owner_id"),
        "status": document["status"],
        "games_count": document.get("games_count", 0),
        "created_at": document["created_at"],
    }


def list_game_databases() -> dict:
    with trace.measure_database_call("mongo"):
        cursor = database.game_databases.find({}, GAME_DATABASE_FIELDS).sort("_id", ASCENDING)
        documents = list(cursor)
    return {"items": [build_game_database(document) for document in documents]}


def get_game_database(database_id: str) -> dict:
    with trace.measure_database_call("mongo"):
        document = database.game_databases.find_one({"_id": database_id}, GAME_DATABASE_FIELDS)
    if document is None:
        raise HTTPException(status_code=404, detail="Game database not found")
    return build_game_database(document)


def create_game_database(name: str, user: dict) -> dict:
    document = {
        "_id": str(ObjectId()),
        "name": name,
        "source": "upload",
        "owner_id": user["id"],
        "status": "ready",
        "games_count": 0,
        "created_at": get_time_as_stored_in_mongo(),
    }
    with trace.measure_database_call("mongo"):
        database.game_databases.insert_one(document)
    return build_game_database(document)


def check_game_database_exists(database_id: str) -> None:
    with trace.measure_database_call("mongo"):
        document = database.game_databases.find_one({"_id": database_id}, {"_id": True})
    if document is None:
        raise HTTPException(status_code=404, detail="Game database not found")
