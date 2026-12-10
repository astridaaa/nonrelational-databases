import hashlib
import json

from redis.exceptions import RedisError

from app import trace
from app.db.redis_client import redis_client


def build_parameters_hash(parameters: dict) -> str:
    parameters_text = json.dumps(parameters, sort_keys=True)
    return hashlib.sha256(parameters_text.encode("utf-8")).hexdigest()


def read_cached_answer(cache_key: str) -> dict | None:
    with trace.measure_database_call("redis"):
        cached_text = redis_client.get(cache_key)
    if cached_text is None:
        return None
    return json.loads(cached_text)


def save_answer_to_cache(cache_key: str, answer: dict, cache_seconds: int) -> None:
    try:
        with trace.measure_database_call("redis"):
            redis_client.set(cache_key, json.dumps(answer), ex=cache_seconds)
    except RedisError:
        return None
