import time

from fastapi import HTTPException

from app import trace
from app.db.redis_client import redis_client

SECONDS_PER_MINUTE = 60


def build_rate_limit_key(action: str, identifier: str, minute: int) -> str:
    return f"rate_limit:{action}:{identifier}:{minute}"


def count_attempt(key: str) -> int:
    with trace.measure_database_call("redis"):
        pipeline = redis_client.pipeline(transaction=True)
        pipeline.incr(key)
        pipeline.expire(key, SECONDS_PER_MINUTE)
        attempt_count, _ = pipeline.execute()
    return attempt_count


def check_rate_limit(action: str, identifier: str, limit: int) -> None:
    now = int(time.time())
    minute = now // SECONDS_PER_MINUTE
    attempt_count = count_attempt(build_rate_limit_key(action, identifier, minute))
    if attempt_count <= limit:
        return
    seconds_left = SECONDS_PER_MINUTE - now % SECONDS_PER_MINUTE
    raise HTTPException(
        status_code=429,
        detail=f"Too many requests, try again in {seconds_left} seconds",
        headers={"Retry-After": str(seconds_left)},
    )
