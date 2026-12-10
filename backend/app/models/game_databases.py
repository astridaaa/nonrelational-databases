from datetime import datetime
from typing import Literal

from pydantic import BaseModel

DatabaseSource = Literal["lichess", "masters", "upload"]
DatabaseStatus = Literal["importing", "ready", "failed"]


class GameDatabase(BaseModel):
    id: str
    name: str
    source: DatabaseSource
    owner_id: str | None
    status: DatabaseStatus
    games_count: int
    created_at: datetime


class GameDatabaseListResponse(BaseModel):
    items: list[GameDatabase]
