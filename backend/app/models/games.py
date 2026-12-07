from datetime import datetime

from pydantic import BaseModel

from app.models.common import PageInfo, Speed


class GamePlayer(BaseModel):
    username: str
    rating: int | None
    rating_change: int | None


class GameAccuracy(BaseModel):
    white: float | None
    black: float | None


class GameSummary(BaseModel):
    id: str
    database_id: str
    white: GamePlayer
    black: GamePlayer
    result: str
    speed: Speed | None
    played_at: datetime | None
    eco_code: str | None
    opening_name: str | None
    ply_count: int


class GameDetail(GameSummary):
    termination: str | None
    time_control: str | None
    moves: list[str]
    evaluations: list[int]
    accuracy: GameAccuracy | None
    view_count: int


class GameListResponse(PageInfo):
    items: list[GameSummary]


class TrendingGame(BaseModel):
    game: GameSummary
    views_today: int


class TrendingGamesResponse(BaseModel):
    date: str
    items: list[TrendingGame]
