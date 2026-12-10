from elasticsearch import ConnectionError as SearchConnectionError
from elasticsearch import ConnectionTimeout as SearchConnectionTimeout
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from neo4j.exceptions import ServiceUnavailable, SessionExpired
from pymongo.errors import ConnectionFailure
from redis.exceptions import ConnectionError as RedisConnectionError
from redis.exceptions import TimeoutError as RedisTimeoutError
from starlette.middleware.base import BaseHTTPMiddleware

from app import settings, trace
from app.db import neo4j_client, search_client
from app.routers import (
    accounts,
    clubs,
    engine,
    friends,
    game_databases,
    games,
    health,
    leaderboard,
    notes,
    openings,
    players,
    position_games,
    reports,
    search,
)

neo4j_client.create_neo4j_constraints()
search_client.create_search_indexes()

app = FastAPI(
    title=settings.APP_TITLE,
    version=settings.APP_VERSION,
    description="Chess analysis and study platform. Backed by MongoDB, Neo4j, Redis, Elasticsearch and Stockfish.",
)


BAD_INPUT_RESPONSE = {
    "description": "Bad input",
    "content": {
        "application/json": {
            "schema": {
                "type": "object",
                "properties": {"detail": {"type": "string"}},
                "required": ["detail"],
            }
        }
    },
}


def describe_validation_error(error: dict) -> str:
    field_names = [str(part) for part in error["loc"] if part not in ("body", "query", "path")]
    if not field_names:
        return error["msg"]
    return f"{'.'.join(field_names)}: {error['msg']}"


def answer_bad_input(request: Request, error: RequestValidationError) -> JSONResponse:
    first_error = error.errors()[0]
    return JSONResponse(status_code=400, content={"detail": describe_validation_error(first_error)})


def answer_mongo_unavailable(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "MongoDB is not available right now, please try again"})


def answer_neo4j_unavailable(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "Neo4j is not available right now, please try again"})


def answer_redis_unavailable(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "Redis is not available right now, please try again"})


def answer_elasticsearch_unavailable(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "Elasticsearch is not available right now, please try again"})


def replace_validation_answer(operation: dict) -> None:
    responses = operation.get("responses", {})
    if "422" not in responses:
        return
    del responses["422"]
    responses["400"] = BAD_INPUT_RESPONSE


def build_openapi_schema() -> dict:
    if app.openapi_schema is not None:
        return app.openapi_schema
    schema = get_openapi(title=app.title, version=app.version, description=app.description, routes=app.routes)
    for path_item in schema["paths"].values():
        for operation in path_item.values():
            replace_validation_answer(operation)
    schema["components"]["schemas"].pop("HTTPValidationError", None)
    schema["components"]["schemas"].pop("ValidationError", None)
    app.openapi_schema = schema
    return schema


app.add_exception_handler(RequestValidationError, answer_bad_input)
app.add_exception_handler(ConnectionFailure, answer_mongo_unavailable)
app.add_exception_handler(ServiceUnavailable, answer_neo4j_unavailable)
app.add_exception_handler(SessionExpired, answer_neo4j_unavailable)
app.add_exception_handler(RedisConnectionError, answer_redis_unavailable)
app.add_exception_handler(RedisTimeoutError, answer_redis_unavailable)
app.add_exception_handler(SearchConnectionError, answer_elasticsearch_unavailable)
app.add_exception_handler(SearchConnectionTimeout, answer_elasticsearch_unavailable)
app.openapi = build_openapi_schema
app.add_middleware(BaseHTTPMiddleware, dispatch=trace.add_trace_headers)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_ORIGIN],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=settings.TRACE_HEADER_NAMES,
)

all_routers = [
    health.router,
    accounts.router,
    games.router,
    position_games.router,
    notes.router,
    friends.router,
    clubs.router,
    leaderboard.router,
    engine.router,
    game_databases.router,
    openings.router,
    search.router,
    players.router,
    reports.router,
]
for router in all_routers:
    app.include_router(router, prefix=settings.API_PREFIX)
