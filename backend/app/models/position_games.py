from datetime import datetime

from pydantic import BaseModel

from app.models.common import PageInfo, Speed
from app.models.games import GamePlayer


class PositionGame(BaseModel):
    id: str
    white: GamePlayer
    black: GamePlayer
    result: str
    speed: Speed | None
    played_at: datetime | None
    ply: int


class PositionGameListResponse(PageInfo):
    items: list[PositionGame]
