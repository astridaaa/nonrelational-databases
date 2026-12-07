from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware

from app import settings, trace
from app.db import mongo_client, neo4j_client
from app.routers import accounts, clubs, engine, friends, games, health, leaderboard, notes

mongo_client.create_mongo_indexes()
neo4j_client.create_neo4j_constraints()

app = FastAPI(
    title=settings.APP_TITLE,
    version=settings.APP_VERSION,
    description="Chess analysis and study platform. Backed by MongoDB, Neo4j, Redis, Elasticsearch and Stockfish.",
)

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
