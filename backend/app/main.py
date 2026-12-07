from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import settings
from app.routers import accounts, clubs, friends, games, health, leaderboard, notes

app = FastAPI(
    title=settings.APP_TITLE,
    version=settings.APP_VERSION,
    description="Archive and study platform for chess games. Backed by MongoDB, Neo4j, Redis and Elasticsearch.",
)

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
]
for router in all_routers:
    app.include_router(router, prefix=settings.API_PREFIX)
