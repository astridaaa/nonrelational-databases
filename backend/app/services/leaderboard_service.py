import secrets
from itertools import islice

from fastapi import HTTPException
from pymongo.cursor import Cursor
from pymongo.errors import PyMongoError
from redis.exceptions import RedisError

from app import trace
from app.db.mongo_client import database
from app.db.redis_client import redis_client

LEADERBOARD_SIZE = 50
LEADERBOARD_FILL_BATCH_SIZE = 1000
FILLING_KEY_SECONDS = 600
LOWEST_POSSIBLE_RATING = 0
RATING_SPEEDS = ["bullet", "blitz", "rapid", "classical"]


def build_leaderboard_key(speed: str) -> str:
    return f"leaderboard:rating:{speed}"


def build_filling_key(speed: str) -> str:
    return f"leaderboard:rating:{speed}:filling:{secrets.token_hex(8)}"


def find_rated_players(speed: str) -> Cursor:
    rating_field = f"ratings.{speed}"
    return database.players.find(
        {rating_field: {"$gte": LOWEST_POSSIBLE_RATING}},
        {rating_field: True},
        batch_size=LEADERBOARD_FILL_BATCH_SIZE,
    )


def read_next_batch(cursor: Cursor, speed: str) -> dict:
    with trace.measure_database_call("mongo"):
        players = list(islice(cursor, LEADERBOARD_FILL_BATCH_SIZE))
    ratings_by_username = {}
    for player in players:
        ratings_by_username[player["_id"]] = player["ratings"][speed]
    return ratings_by_username


def add_batch_to_filling_key(filling_key: str, ratings_by_username: dict) -> None:
    with trace.measure_database_call("redis"):
        pipeline = redis_client.pipeline(transaction=False)
        pipeline.zadd(filling_key, ratings_by_username)
        pipeline.expire(filling_key, FILLING_KEY_SECONDS)
        pipeline.execute()


def copy_rated_players(speed: str, filling_key: str) -> int:
    player_count = 0
    with find_rated_players(speed) as cursor:
        batch = read_next_batch(cursor, speed)
        while batch:
            add_batch_to_filling_key(filling_key, batch)
            player_count = player_count + len(batch)
            batch = read_next_batch(cursor, speed)
    return player_count


def replace_leaderboard(speed: str, filling_key: str, player_count: int) -> None:
    leaderboard_key = build_leaderboard_key(speed)
    with trace.measure_database_call("redis"):
        if player_count == 0:
            redis_client.delete(leaderboard_key)
            return
        pipeline = redis_client.pipeline(transaction=True)
        pipeline.rename(filling_key, leaderboard_key)
        pipeline.persist(leaderboard_key)
        pipeline.execute()


def fill_rating_leaderboard(speed: str) -> int:
    filling_key = build_filling_key(speed)
    player_count = copy_rated_players(speed, filling_key)
    replace_leaderboard(speed, filling_key, player_count)
    return player_count


def fill_rating_leaderboards() -> dict:
    player_counts = {}
    for speed in RATING_SPEEDS:
        player_counts[speed] = fill_rating_leaderboard(speed)
    return player_counts


def read_top_players(speed: str) -> list:
    with trace.measure_database_call("redis"):
        return redis_client.zrevrange(build_leaderboard_key(speed), 0, LEADERBOARD_SIZE - 1, withscores=True)


def read_or_fill_top_players(speed: str) -> list:
    top_players = read_top_players(speed)
    if top_players:
        return top_players
    fill_rating_leaderboard(speed)
    return read_top_players(speed)


def get_rating_leaderboard(speed: str) -> dict:
    try:
        top_players = read_or_fill_top_players(speed)
    except (RedisError, PyMongoError):
        raise HTTPException(status_code=503, detail="The leaderboard is not available right now")
    entries = []
    for position, (username, rating) in enumerate(top_players):
        entries.append({"rank": position + 1, "player_username": username, "rating": int(rating)})
    return {"speed": speed, "items": entries}
