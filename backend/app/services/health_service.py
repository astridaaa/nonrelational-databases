from neo4j.exceptions import DriverError, Neo4jError
from pymongo.errors import PyMongoError
from redis.exceptions import RedisError

from app import trace
from app.db.mongo_client import database
from app.db.neo4j_client import neo4j_driver
from app.db.redis_client import redis_client
from app.db.search_client import search_client


def is_mongo_reachable() -> bool:
    try:
        with trace.measure_database_call("mongo"):
            database.command("ping")
    except PyMongoError:
        return False
    return True


def is_redis_reachable() -> bool:
    try:
        with trace.measure_database_call("redis"):
            redis_client.ping()
    except RedisError:
        return False
    return True


def is_neo4j_reachable() -> bool:
    try:
        with trace.measure_database_call("neo4j"):
            neo4j_driver.verify_connectivity()
    except (DriverError, Neo4jError, ValueError):
        return False
    return True


def is_elasticsearch_reachable() -> bool:
    with trace.measure_database_call("elasticsearch"):
        return search_client.ping()


def describe_status(is_reachable: bool) -> str:
    if is_reachable:
        return "ok"
    return "down"


def check_databases() -> dict:
    is_mongo_ok = is_mongo_reachable()
    is_redis_ok = is_redis_reachable()
    is_neo4j_ok = is_neo4j_reachable()
    is_elasticsearch_ok = is_elasticsearch_reachable()
    are_all_ok = is_mongo_ok and is_redis_ok and is_neo4j_ok and is_elasticsearch_ok
    return {
        "status": describe_status(are_all_ok),
        "mongo": describe_status(is_mongo_ok),
        "redis": describe_status(is_redis_ok),
        "neo4j": describe_status(is_neo4j_ok),
        "elasticsearch": describe_status(is_elasticsearch_ok),
    }
