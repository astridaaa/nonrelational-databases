from pydantic import BaseModel

from app.models.common import Speed


class LeaderboardEntry(BaseModel):
    rank: int
    player_username: str
    rating: int


class LeaderboardResponse(BaseModel):
    speed: Speed
    items: list[LeaderboardEntry]
