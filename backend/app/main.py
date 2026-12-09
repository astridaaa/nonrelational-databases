from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app import settings, trace
from app.db import neo4j_client
from app.routers import accounts, clubs, engine, friends, games, health, leaderboard, notes

neo4j_client.create_neo4j_constraints()

app = FastAPI(
    title=settings.APP_TITLE,
    version=settings.APP_VERSION,
    description="Chess analysis and study platform. Backed by MongoDB, Neo4j, Redis, Elasticsearch and Stockfish.",
)


def describe_validation_error(error: dict) -> str:
    field_names = [str(part) for part in error["loc"] if part not in ("body", "query", "path")]
    if not field_names:
        return error["msg"]
    return f"{'.'.join(field_names)}: {error['msg']}"


def answer_bad_input(request: Request, error: RequestValidationError) -> JSONResponse:
    first_error = error.errors()[0]
    return JSONResponse(status_code=400, content={"detail": describe_validation_error(first_error)})


app.add_exception_handler(RequestValidationError, answer_bad_input)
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
    notes.router,
    friends.router,
    clubs.router,
    leaderboard.router,
    engine.router,
]
for router in all_routers:
    app.include_router(router, prefix=settings.API_PREFIX)
