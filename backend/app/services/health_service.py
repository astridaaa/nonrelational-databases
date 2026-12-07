import time

from neo4j.exceptions import DriverError, Neo4jError
from pymongo.errors import PyMongoError
from redis.exceptions import RedisError

from app import trace
from app.db.mongo_client import database
from app.db.neo4j_client import neo4j_driver
from app.db.redis_client import redis_client


def is_mongo_reachable() -> bool:
    start_time = time.perf_counter()
    is_reachable = True
    try:
        database.command("ping")
    except PyMongoError:
        is_reachable = False
    trace.record_database_call("mongo", trace.get_elapsed_milliseconds(start_time))
    return is_reachable


def is_redis_reachable() -> bool:
    start_time = time.perf_counter()
    is_reachable = True
    try:
        redis_client.ping()
    except RedisError:
        is_reachable = False
    trace.record_database_call("redis", trace.get_elapsed_milliseconds(start_time))
    return is_reachable


def is_neo4j_reachable() -> bool:
    start_time = time.perf_counter()
    is_reachable = True
    try:
        neo4j_driver.verify_connectivity()
    except (DriverError, Neo4jError, ValueError):
        is_reachable = False
    trace.record_database_call("neo4j", trace.get_elapsed_milliseconds(start_time))
    return is_reachable


def describe_status(is_reachable: bool) -> str:
    if is_reachable:
        return "ok"
    return "down"


def check_databases() -> dict:
    is_mongo_ok = is_mongo_reachable()
    is_redis_ok = is_redis_reachable()
    is_neo4j_ok = is_neo4j_reachable()
    are_all_ok = is_mongo_ok and is_redis_ok and is_neo4j_ok
    return {
        "status": describe_status(are_all_ok),
        "mongo": describe_status(is_mongo_ok),
        "redis": describe_status(is_redis_ok),
        "neo4j": describe_status(is_neo4j_ok),
    }
