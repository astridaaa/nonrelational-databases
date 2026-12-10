from datetime import date
from typing import Literal

from pydantic import BaseModel

from app.models.common import Speed

ReportInterval = Literal["day", "week", "month"]
GameLengthGroup = Literal["all", "opening", "player", "speed"]
AccuracyGroup = Literal["player", "opening", "month"]
ActivityMetric = Literal["registrations", "notes", "game_views"]
ActivityGroup = Literal["age", "writer"]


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


class EventPeriod(BaseModel):
    date_from: date
    date_to: date


class ActivityPoint(BaseModel):
    period_start: date
    count: int


class ActivityResponse(EventPeriod):
    metric: ActivityMetric
    interval: ReportInterval
    items: list[ActivityPoint]


class CommunityAveragesResponse(BaseModel):
    notes: int
    comments: int
    likes: int
    users: int
    friendships: int
    comments_per_note: float
    likes_per_note: float
    friends_per_user: float


class GroupActivity(BaseModel):
    group: str
    users: int
    actions: int
    active_user_days: int
    actions_per_active_user_per_day: float


class ActivityByGroupResponse(EventPeriod):
    group_by: ActivityGroup
    items: list[GroupActivity]
