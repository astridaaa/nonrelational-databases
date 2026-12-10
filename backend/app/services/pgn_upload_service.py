import logging
from itertools import islice

from fastapi import BackgroundTasks, HTTPException, UploadFile
from redis.exceptions import RedisError

from app import trace
from app.db.mongo_client import database
from app.db.redis_client import redis_client
from app.importer.game_saver import (
    IMPORT_BATCH_SIZE,
    add_new_games_to_database,
    delete_database_caches,
    drop_existing_games,
    insert_new_games,
    remove_unfinished_games,
    set_database_status,
)
from app.importer.upload_games import build_uploaded_game_record, read_uploaded_games
from app.services.event_service import record_event
from app.services.game_database_service import get_game_database

UPLOAD_GAME_LIMIT = 2000
PGN_SIZE_LIMIT_MEGABYTES = 5
PGN_SIZE_LIMIT_BYTES = PGN_SIZE_LIMIT_MEGABYTES * 1024 * 1024
PGN_FILE_ENDING = ".pgn"
IMPORT_LOCK_SECONDS = 600
BUILT_IN_DATABASE_IDS = ("lichess", "masters")

logger = logging.getLogger("uvicorn.error")


def check_upload_is_allowed(database_id: str, user: dict) -> None:
    if database_id in BUILT_IN_DATABASE_IDS:
        raise HTTPException(status_code=400, detail="Games cannot be uploaded into a built-in database")
    with trace.measure_database_call("mongo"):
        document = database.game_databases.find_one({"_id": database_id}, {"owner_id": True})
    if document is None:
        raise HTTPException(status_code=404, detail="Game database not found")
    if document.get("owner_id") != user["id"]:
        raise HTTPException(status_code=403, detail="Only the owner can add games to this database")


def read_pgn_content(upload: UploadFile) -> bytes:
    if not (upload.filename or "").lower().endswith(PGN_FILE_ENDING):
        raise HTTPException(status_code=400, detail="Choose a .pgn file")
    content = upload.file.read(PGN_SIZE_LIMIT_BYTES + 1)
    if len(content) > PGN_SIZE_LIMIT_BYTES:
        raise HTTPException(status_code=413, detail=f"The file is larger than {PGN_SIZE_LIMIT_MEGABYTES} MB")
    return content


def build_import_lock_key(database_id: str) -> str:
    return f"lock:database_import:{database_id}"


def take_import_lock(database_id: str) -> bool:
    try:
        with trace.measure_database_call("redis"):
            is_taken = redis_client.set(build_import_lock_key(database_id), "locked", nx=True, ex=IMPORT_LOCK_SECONDS)
    except RedisError:
        raise HTTPException(status_code=503, detail="Files cannot be uploaded right now, please try again")
    return bool(is_taken)


def release_import_lock(database_id: str) -> None:
    try:
        with trace.measure_database_call("redis"):
            redis_client.delete(build_import_lock_key(database_id))
    except RedisError as error:
        logger.error("The import lock of %s was not released: %s", database_id, error)


def save_uploaded_batch(records: list, database_id: str) -> None:
    new_records = insert_new_games(drop_existing_games(records))
    if not new_records:
        return
    try:
        add_new_games_to_database(new_records, database_id)
    except Exception:
        remove_unfinished_games(new_records)
        raise


def save_uploaded_games(database_id: str, content: bytes) -> None:
    batch = []
    for game in islice(read_uploaded_games(content), UPLOAD_GAME_LIMIT):
        record = build_uploaded_game_record(database_id, game)
        if record is not None:
            batch.append(record)
        if len(batch) == IMPORT_BATCH_SIZE:
            save_uploaded_batch(batch, database_id)
            batch = []
    if batch:
        save_uploaded_batch(batch, database_id)


def finish_upload(database_id: str, status: str) -> None:
    try:
        delete_database_caches(database_id)
    except RedisError as error:
        logger.error("The explorer and position game caches of %s were not deleted: %s", database_id, error)
    try:
        set_database_status(database_id, status)
    finally:
        release_import_lock(database_id)


def import_uploaded_games(database_id: str, content: bytes) -> None:
    status = "failed"
    try:
        save_uploaded_games(database_id, content)
        status = "ready"
    except Exception:
        logger.exception("The PGN upload into %s failed", database_id)
    finally:
        finish_upload(database_id, status)


def mark_database_as_importing(database_id: str) -> dict:
    try:
        with trace.measure_database_call("mongo"):
            set_database_status(database_id, "importing")
        return get_game_database(database_id)
    except Exception:
        release_import_lock(database_id)
        raise


def start_pgn_upload(database_id: str, upload: UploadFile, user: dict, background_tasks: BackgroundTasks) -> dict:
    check_upload_is_allowed(database_id, user)
    content = read_pgn_content(upload)
    if not take_import_lock(database_id):
        raise HTTPException(status_code=409, detail="A file is already being imported into this database")
    game_database = mark_database_as_importing(database_id)
    background_tasks.add_task(record_event, "pgn_upload", user["id"], "game_database", database_id)
    background_tasks.add_task(import_uploaded_games, database_id, content)
    return game_database
