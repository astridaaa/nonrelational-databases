from fastapi import HTTPException
from pymongo import ASCENDING, DESCENDING
from redis.exceptions import RedisError

from app import trace
from app.db.mongo_client import database
from app.importer.game_parsing import compute_position_key
from app.models.common import PageSettings
from app.page_settings import build_page, count_skipped_items
from app.services.cache_service import read_cached_answer, save_answer_to_cache
from app.services.engine_service import read_board_from_fen
from app.services.game_database_service import check_game_database_exists
from app.services.game_service import NEWEST_FIRST, build_game_player, find_known_speed

POSITION_GAMES_CACHE_SECONDS = 300
DEEPEST_RESULT = 10000
POSITION_GAMES_INDEX = [
    ("database_id", ASCENDING),
    ("position_keys", ASCENDING),
    ("played_at", DESCENDING),
    ("_id", DESCENDING),
]
POSITION_GAME_FIELDS = {"white": True, "black": True, "result": True, "speed": True, "played_at": True}


def check_page_is_not_too_deep(page_settings: PageSettings) -> None:
    if page_settings.page * page_settings.page_size > DEEPEST_RESULT:
        raise HTTPException(status_code=400, detail=f"Only the first {DEEPEST_RESULT} games can be paged through")


def build_position_games_cache_key(database_id: str, position_key: int, page_settings: PageSettings) -> str:
    return f"cache:position_games:{database_id}:{position_key}:{page_settings.page}:{page_settings.page_size}"


def build_position_filter(database_id: str, position_key: int) -> dict:
    return {"database_id": database_id, "position_keys": position_key}


def build_position_projection(position_key: int) -> dict:
    projection = dict(POSITION_GAME_FIELDS)
    projection["ply"] = {"$indexOfArray": ["$position_keys", position_key]}
    return projection


def find_position_game_page(database_id: str, position_key: int, page_settings: PageSettings) -> list:
    game_filter = build_position_filter(database_id, position_key)
    projection = build_position_projection(position_key)
    with trace.measure_database_call("mongo"):
        cursor = database.games.find(game_filter, projection).hint(POSITION_GAMES_INDEX)
        cursor = cursor.sort(NEWEST_FIRST).skip(count_skipped_items(page_settings)).limit(page_settings.page_size)
        return list(cursor)


def count_position_games(database_id: str, position_key: int) -> int:
    game_filter = build_position_filter(database_id, position_key)
    with trace.measure_database_call("mongo"):
        return database.games.count_documents(game_filter, hint=POSITION_GAMES_INDEX)


def build_position_game(document: dict) -> dict:
    played_at = document.get("played_at")
    if played_at is not None:
        played_at = played_at.isoformat()
    return {
        "id": document["_id"],
        "white": build_game_player(document["white"]),
        "black": build_game_player(document["black"]),
        "result": document["result"],
        "speed": find_known_speed(document.get("speed")),
        "played_at": played_at,
        "ply": document["ply"],
    }


def find_position_games(database_id: str, position_key: int, page_settings: PageSettings) -> dict:
    check_game_database_exists(database_id)
    documents = find_position_game_page(database_id, position_key, page_settings)
    total = count_position_games(database_id, position_key)
    items = [build_position_game(document) for document in documents]
    return build_page(items, total, page_settings)


def list_position_games(fen: str, database_id: str, page_settings: PageSettings) -> dict:
    check_page_is_not_too_deep(page_settings)
    position_key = compute_position_key(read_board_from_fen(fen))
    cache_key = build_position_games_cache_key(database_id, position_key, page_settings)
    try:
        cached_answer = read_cached_answer(cache_key)
    except RedisError:
        return find_position_games(database_id, position_key, page_settings)
    trace.record_cache_result(cached_answer is not None)
    if cached_answer is not None:
        return cached_answer
    answer = find_position_games(database_id, position_key, page_settings)
    save_answer_to_cache(cache_key, answer, POSITION_GAMES_CACHE_SECONDS)
    return answer
