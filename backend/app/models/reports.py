from datetime import date
from typing import Literal

from pydantic import BaseModel

from app.models.common import Speed

ReportInterval = Literal["day", "week", "month"]
GameLengthGroup = Literal["all", "opening", "player", "speed"]
AccuracyGroup = Literal["player", "opening", "month"]


class ReportDates(BaseModel):
    played_from: date | None
    played_to: date | None


class OpeningWinRate(BaseModel):
    opening_name: str
    games: int
    wins: int
    draws: int
    losses: int
    win_rate: float


class WinRateByOpeningResponse(ReportDates):
    player: str
    min_games: int
    items: list[OpeningWinRate]


class RatingPoint(BaseModel):
    period_start: date
    average_rating: int
    games: int


class RatingHistoryResponse(ReportDates):
    player: str
    speed: Speed
    interval: ReportInterval
    items: list[RatingPoint]


class GameLengthItem(BaseModel):
    group: str
    games: int
    average_moves: float


class GameLengthResponse(ReportDates):
    group_by: GameLengthGroup
    items: list[GameLengthItem]


class AccuracyItem(BaseModel):
    group: str
    games: int
    average_accuracy: float


class AccuracyResponse(ReportDates):
    player: str | None
    group_by: AccuracyGroup
    items: list[AccuracyItem]
