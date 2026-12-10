from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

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


class GameDatabaseCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=60)


class GameDatabaseListResponse(BaseModel):
    items: list[GameDatabase]
