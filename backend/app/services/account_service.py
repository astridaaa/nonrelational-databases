import secrets
import time
from datetime import datetime, timezone

import bcrypt
from bson import ObjectId
from fastapi import BackgroundTasks, HTTPException
from neo4j.exceptions import DriverError, Neo4jError
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app import trace
from app.db.mongo_client import database
from app.db.neo4j_client import run_neo4j_query
from app.db.redis_client import redis_client
from app.models.accounts import LoginRequest, RegisterRequest, UpdateMyProfileRequest
from app.services import sample_data
from app.services.event_service import record_event
from app.services.search_index_service import index_user

SESSION_SECONDS = 24 * 60 * 60
SESSION_TOKEN_BYTES = 32
BCRYPT_MAX_PASSWORD_BYTES = 72
DEFAULT_COMMENT_POLICY = "everyone"
PROFILE_FIELDS_THAT_CAN_BE_EMPTY = ["player_username"]
HIDDEN_FIELDS = {"password_hash": False}

CREATE_USER_NODE_QUERY = """
MERGE (user:User {id: $user_id})
SET user.username = $username
"""

LINK_USER_TO_PLAYER_QUERY = """
MATCH (user:User {id: $user_id})
OPTIONAL MATCH (user)-[old_link:PLAYS_AS]->(:Player)
DELETE old_link
WITH DISTINCT user
MATCH (player:Player {username: $player_username})
MERGE (user)-[:PLAYS_AS]->(player)
"""


def build_session_key(token: str) -> str:
    return f"session:{token}"


def build_user_from_document(document: dict) -> dict:
    user = dict(document)
    user["id"] = str(user.pop("_id"))
    user.pop("password_hash", None)
    return user


def build_public_user(user: dict) -> dict:
    return {
        "id": user["id"],
        "username": user["username"],
        "display_name": user["display_name"],
        "country": user["country"],
        "player_username": user["player_username"],
    }


def is_password_too_long(password: str) -> bool:
    return len(password.encode("utf-8")) > BCRYPT_MAX_PASSWORD_BYTES


def hash_password(password: str) -> str:
    password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return password_hash.decode("utf-8")


def is_password_correct(password: str, password_hash: str) -> bool:
    if is_password_too_long(password):
        return False
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def find_user_document_by_username(username: str) -> dict | None:
    start_time = time.perf_counter()
    try:
        return database.users.find_one({"username": username})
    finally:
        trace.record_database_call("mongo", trace.get_elapsed_milliseconds(start_time))


def find_user_by_id(user_id: str) -> dict | None:
    if not ObjectId.is_valid(user_id):
        return None
    start_time = time.perf_counter()
    try:
        document = database.users.find_one({"_id": ObjectId(user_id)}, HIDDEN_FIELDS)
    finally:
        trace.record_database_call("mongo", trace.get_elapsed_milliseconds(start_time))
    if document is None:
        return None
    return build_user_from_document(document)


def insert_user_document(document: dict) -> str:
    start_time = time.perf_counter()
    try:
        result = database.users.insert_one(document)
    finally:
        trace.record_database_call("mongo", trace.get_elapsed_milliseconds(start_time))
    return str(result.inserted_id)


def delete_user_document(user_id: str) -> None:
    start_time = time.perf_counter()
    try:
        database.users.delete_one({"_id": ObjectId(user_id)})
    finally:
        trace.record_database_call("mongo", trace.get_elapsed_milliseconds(start_time))


def update_user_document(user_id: str, changes: dict) -> dict:
    start_time = time.perf_counter()
    try:
        document = database.users.find_one_and_update(
            {"_id": ObjectId(user_id)},
            {"$set": changes},
            projection=HIDDEN_FIELDS,
            return_document=ReturnDocument.AFTER,
        )
    finally:
        trace.record_database_call("mongo", trace.get_elapsed_milliseconds(start_time))
    if document is None:
        raise HTTPException(status_code=404, detail="User not found")
    return build_user_from_document(document)


def create_user_node(user_id: str, username: str) -> None:
    run_neo4j_query(CREATE_USER_NODE_QUERY, {"user_id": user_id, "username": username})


def link_user_to_player(user_id: str, player_username: str | None) -> None:
    run_neo4j_query(LINK_USER_TO_PLAYER_QUERY, {"user_id": user_id, "player_username": player_username})


def create_session(user: dict) -> str:
    token = secrets.token_urlsafe(SESSION_TOKEN_BYTES)
    session = {
        "user_id": user["id"],
        "username": user["username"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    start_time = time.perf_counter()
    try:
        pipeline = redis_client.pipeline(transaction=True)
        pipeline.hset(build_session_key(token), mapping=session)
        pipeline.expire(build_session_key(token), SESSION_SECONDS)
        pipeline.execute()
    finally:
        trace.record_database_call("redis", trace.get_elapsed_milliseconds(start_time))
    return token


def find_session(token: str) -> dict:
    start_time = time.perf_counter()
    try:
        return redis_client.hgetall(build_session_key(token))
    finally:
        trace.record_database_call("redis", trace.get_elapsed_milliseconds(start_time))


def delete_session(token: str) -> None:
    start_time = time.perf_counter()
    try:
        redis_client.delete(build_session_key(token))
    finally:
        trace.record_database_call("redis", trace.get_elapsed_milliseconds(start_time))


def find_user_by_session_token(token: str) -> dict | None:
    session = find_session(token)
    if not session:
        return None
    return find_user_by_id(session["user_id"])


def find_display_names(user_ids: list) -> dict:
    object_ids = [ObjectId(user_id) for user_id in user_ids if ObjectId.is_valid(user_id)]
    if not object_ids:
        return {}
    start_time = time.perf_counter()
    try:
        documents = database.users.find({"_id": {"$in": object_ids}}, {"display_name": True})
        display_names = {}
        for document in documents:
            display_names[str(document["_id"])] = document["display_name"]
        return display_names
    finally:
        trace.record_database_call("mongo", trace.get_elapsed_milliseconds(start_time))


def build_new_user_document(request: RegisterRequest) -> dict:
    return {
        "username": request.username,
        "email": request.email.lower(),
        "password_hash": hash_password(request.password),
        "display_name": request.display_name,
        "birth_year": request.birth_year,
        "country": request.country.upper(),
        "player_username": request.player_username,
        "default_comment_policy": DEFAULT_COMMENT_POLICY,
        "created_at": datetime.now(timezone.utc),
    }


def save_new_user(document: dict) -> str:
    try:
        return insert_user_document(document)
    except DuplicateKeyError as error:
        key_pattern = error.details.get("keyPattern", {})
        if "email" in key_pattern:
            raise HTTPException(status_code=409, detail="Email is already registered")
        raise HTTPException(status_code=409, detail="Username is already taken")


def create_user_in_graph(user_id: str, username: str, player_username: str | None) -> None:
    try:
        create_user_node(user_id, username)
        link_user_to_player(user_id, player_username)
    except (DriverError, Neo4jError, ValueError):
        delete_user_document(user_id)
        raise HTTPException(status_code=503, detail="Could not create the account, please try again")


def register_user(request: RegisterRequest, background_tasks: BackgroundTasks) -> dict:
    if is_password_too_long(request.password):
        raise HTTPException(status_code=400, detail="Password is too long")
    user_id = save_new_user(build_new_user_document(request))
    create_user_in_graph(user_id, request.username, request.player_username)
    user = find_user_by_id(user_id)
    token = create_session(user)
    background_tasks.add_task(record_event, "register", user_id, None, None)
    background_tasks.add_task(index_user, build_public_user(user))
    return {"token": token, "user": user}


def log_in_user(request: LoginRequest, background_tasks: BackgroundTasks) -> dict:
    document = find_user_document_by_username(request.username)
    if document is None:
        raise HTTPException(status_code=401, detail="Wrong username or password")
    if not is_password_correct(request.password, document["password_hash"]):
        raise HTTPException(status_code=401, detail="Wrong username or password")
    user = build_user_from_document(document)
    token = create_session(user)
    background_tasks.add_task(record_event, "login", user["id"], None, None)
    return {"token": token, "user": user}


def log_out_user(token: str) -> dict:
    delete_session(token)
    return {"message": "Logged out"}


def get_my_profile(current_user: dict) -> dict:
    return current_user


def check_profile_changes_are_not_empty(changes: dict) -> None:
    for field_name, new_value in changes.items():
        if new_value is None and field_name not in PROFILE_FIELDS_THAT_CAN_BE_EMPTY:
            raise HTTPException(status_code=400, detail=f"{field_name} cannot be empty")


def update_my_profile(current_user: dict, request: UpdateMyProfileRequest, background_tasks: BackgroundTasks) -> dict:
    changes = request.model_dump(exclude_unset=True)
    check_profile_changes_are_not_empty(changes)
    if not changes:
        return current_user
    if "country" in changes:
        changes["country"] = changes["country"].upper()
    updated_user = update_user_document(current_user["id"], changes)
    if "player_username" in changes:
        link_user_to_player(updated_user["id"], updated_user["player_username"])
    background_tasks.add_task(index_user, build_public_user(updated_user))
    return updated_user


def get_public_user(user_id: str) -> dict:
    user = find_user_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return build_public_user(user)


def export_my_data(current_user: dict) -> dict:
    note = sample_data.build_sample_note(sample_data.SAMPLE_NOTE_ID, sample_data.SAMPLE_GAME_ID)
    comment = sample_data.build_sample_comment(sample_data.SAMPLE_COMMENT_ID, sample_data.SAMPLE_NOTE_ID)
    comment["author_id"] = current_user["id"]
    comment["author_username"] = current_user["username"]
    like = {"note_id": sample_data.SAMPLE_NOTE_ID, "created_at": sample_data.SAMPLE_TIME}
    return {
        "exported_at": datetime.now(timezone.utc),
        "notes": [note],
        "comments": [comment],
        "likes": [like],
    }
