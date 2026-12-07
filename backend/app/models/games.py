from datetime import datetime

from pydantic import BaseModel

from app.models.common import PageInfo, Speed


class GamePlayer(BaseModel):
    username: str
    rating: int
    rating_change: int | None


class GameAccuracy(BaseModel):
    white: float | None
    black: float | None


class GameSummary(BaseModel):
    id: str
    white: GamePlayer
    black: GamePlayer
    result: str
    speed: Speed
    played_at: datetime
    eco_code: str
    opening_name: str
    ply_count: int


class GameDetail(GameSummary):
    termination: str
    time_control: str
    moves: list[str]
    evaluations: list[int]
    accuracy: GameAccuracy
    view_count: int


class GameListResponse(PageInfo):
    items: list[GameSummary]


class TrendingGame(BaseModel):
    game: GameSummary
    views_today: int


class TrendingGamesResponse(BaseModel):
    date: str
    items: list[TrendingGame]
