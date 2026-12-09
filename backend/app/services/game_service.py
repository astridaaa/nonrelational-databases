import time
from datetime import datetime, timezone

from fastapi import BackgroundTasks, HTTPException
from pymongo import DESCENDING, ReturnDocument
from redis.exceptions import RedisError

from app import trace
from app.db.mongo_client import database
from app.db.redis_client import redis_client
from app.models.common import PageSettings
from app.services.event_service import record_event

TRENDING_SECONDS = 48 * 60 * 60
TRENDING_GAME_LIMIT = 10
NEWEST_FIRST = [("played_at", DESCENDING), ("_id", DESCENDING)]
SUMMARY_FIELDS = [
    "database_id",
    "white",
    "black",
    "result",
    "speed",
    "played_at",
    "eco_code",
    "opening_name",
    "ply_count",
]


def get_today_in_utc() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def build_trending_key(date_text: str) -> str:
    return f"trending:games:{date_text}"


def build_game_player(player: dict) -> dict:
    return {
        "username": player["username"],
        "rating": player.get("rating"),
        "rating_change": player.get("rating_change"),
    }


def build_game_accuracy(accuracy: dict | None) -> dict | None:
    if accuracy is None:
        return None
    return {"white": accuracy.get("white"), "black": accuracy.get("black")}


def build_game_summary(document: dict) -> dict:
    return {
        "id": document["_id"],
        "database_id": document["database_id"],
        "white": build_game_player(document["white"]),
        "black": build_game_player(document["black"]),
        "result": document["result"],
        "speed": document.get("speed"),
        "played_at": document.get("played_at"),
        "eco_code": document.get("eco_code"),
        "opening_name": document.get("opening_name"),
        "ply_count": document["ply_count"],
    }


def build_game_detail(document: dict) -> dict:
    game = build_game_summary(document)
    game["termination"] = document.get("termination")
    game["time_control"] = document.get("time_control")
    game["moves"] = document["moves"]
    game["evaluations"] = document.get("evaluations") or []
    game["accuracy"] = build_game_accuracy(document.get("accuracy"))
    game["view_count"] = document["view_count"]
    return game


def build_game_filter(database_id: str | None) -> dict:
    if database_id is None:
        return {}
    return {"database_id": database_id}


def find_game_page(game_filter: dict, page_settings: PageSettings) -> list:
    skipped_games = (page_settings.page - 1) * page_settings.page_size
    start_time = time.perf_counter()
    try:
        cursor = database.games.find(game_filter, SUMMARY_FIELDS)
        cursor = cursor.sort(NEWEST_FIRST).skip(skipped_games).limit(page_settings.page_size)
        return list(cursor)
    finally:
        trace.record_database_call("mongo", trace.get_elapsed_milliseconds(start_time))


def count_games(game_filter: dict) -> int:
    start_time = time.perf_counter()
    try:
        if not game_filter:
            return database.games.estimated_document_count()
        return database.games.count_documents(game_filter)
    finally:
        trace.record_database_call("mongo", trace.get_elapsed_milliseconds(start_time))


def list_games(database_id: str | None, page_settings: PageSettings) -> dict:
    game_filter = build_game_filter(database_id)
    documents = find_game_page(game_filter, page_settings)
    total = count_games(game_filter)
    return {
        "page": page_settings.page,
        "page_size": page_settings.page_size,
        "total": total,
        "items": [build_game_summary(document) for document in documents],
    }


def find_game_and_count_view(game_id: str) -> dict | None:
    start_time = time.perf_counter()
    try:
        return database.games.find_one_and_update(
            {"_id": game_id},
            {"$inc": {"view_count": 1}},
            return_document=ReturnDocument.AFTER,
        )
    finally:
        trace.record_database_call("mongo", trace.get_elapsed_milliseconds(start_time))


def add_trending_view(game_id: str) -> None:
    trending_key = build_trending_key(get_today_in_utc())
    start_time = time.perf_counter()
    try:
        pipeline = redis_client.pipeline(transaction=True)
        pipeline.zincrby(trending_key, 1, game_id)
        pipeline.expire(trending_key, TRENDING_SECONDS)
        pipeline.execute()
    finally:
        trace.record_database_call("redis", trace.get_elapsed_milliseconds(start_time))


def add_trending_view_if_redis_is_up(game_id: str) -> None:
    try:
        add_trending_view(game_id)
    except RedisError:
        return None


def get_game(game_id: str, viewer: dict | None, background_tasks: BackgroundTasks) -> dict:
    document = find_game_and_count_view(game_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Game not found")
    add_trending_view_if_redis_is_up(game_id)
    viewer_id = None
    if viewer is not None:
        viewer_id = viewer["id"]
    background_tasks.add_task(record_event, "game_view", viewer_id, "game", game_id)
    return build_game_detail(document)


def find_top_trending_game_ids(date_text: str) -> list:
    start_time = time.perf_counter()
    try:
        trending_key = build_trending_key(date_text)
        return redis_client.zrange(trending_key, 0, TRENDING_GAME_LIMIT - 1, desc=True, withscores=True)
    except RedisError:
        raise HTTPException(status_code=503, detail="Trending games are not available right now")
    finally:
        trace.record_database_call("redis", trace.get_elapsed_milliseconds(start_time))


def find_games_by_ids(game_ids: list) -> dict:
    start_time = time.perf_counter()
    try:
        documents = database.games.find({"_id": {"$in": game_ids}}, SUMMARY_FIELDS)
        games_by_id = {}
        for document in documents:
            games_by_id[document["_id"]] = document
        return games_by_id
    finally:
        trace.record_database_call("mongo", trace.get_elapsed_milliseconds(start_time))


def list_trending_games() -> dict:
    date_text = get_today_in_utc()
    top_games = find_top_trending_game_ids(date_text)
    if not top_games:
        return {"date": date_text, "items": []}
    games_by_id = find_games_by_ids([game_id for game_id, views in top_games])
    items = []
    for game_id, views in top_games:
        if game_id not in games_by_id:
            continue
        items.append({"game": build_game_summary(games_by_id[game_id]), "views_today": int(views)})
    return {"date": date_text, "items": items}
