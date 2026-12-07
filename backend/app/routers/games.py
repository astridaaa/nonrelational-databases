from fastapi import APIRouter, Depends

from app.current_user import get_optional_current_user
from app.models.common import PageSettings
from app.models.games import GameDetail, GameListResponse, TrendingGamesResponse
from app.page_settings import get_page_settings
from app.services import game_service

router = APIRouter(tags=["Games"])


@router.get(
    "/games",
    response_model=GameListResponse,
    summary="List games",
    description="Returns games from MongoDB, newest first. Send `database_id` (for example `lichess` or `masters`) to list one game database only.",
)
def list_games(database_id: str | None = None, page_settings: PageSettings = Depends(get_page_settings)):
    return game_service.list_games(database_id, page_settings)


@router.get(
    "/games/{game_id}",
    response_model=GameDetail,
    summary="Get one game",
    description="Returns a game with all moves and evaluations in centipawns from MongoDB, and counts the view in Redis trending. Login is optional: a token, if sent, links the view to the user.",
)
def get_game(game_id: str, viewer: dict | None = Depends(get_optional_current_user)):
    return game_service.get_game(game_id, viewer)


@router.get(
    "/trending-games",
    response_model=TrendingGamesResponse,
    summary="Most viewed games today",
    description="Reads the Redis sorted set `trending:games:{date}`.",
)
def list_trending_games():
    return game_service.list_trending_games()
