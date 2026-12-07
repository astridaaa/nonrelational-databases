from fastapi import APIRouter

from app.models.common import Speed
from app.models.leaderboard import LeaderboardResponse
from app.services import leaderboard_service

router = APIRouter(tags=["Leaderboard"])


@router.get(
    "/leaderboard",
    response_model=LeaderboardResponse,
    summary="Rating leaderboard for one speed",
    description="Reads the Redis sorted set `leaderboard:rating:{speed}`.",
)
def get_leaderboard(speed: Speed = "blitz"):
    return leaderboard_service.get_rating_leaderboard(speed)
