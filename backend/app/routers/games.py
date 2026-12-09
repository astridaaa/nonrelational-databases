from fastapi import APIRouter, BackgroundTasks, Depends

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
    description="Returns game summaries from MongoDB, newest first (games without a date last). Send `database_id` (for example `lichess` or `masters`) to list one game database only. Moves and evaluations are only in `GET /games/{game_id}`.",
)
def list_games(database_id: str | None = None, page_settings: PageSettings = Depends(get_page_settings)):
    return game_service.list_games(database_id, page_settings)


@router.get(
    "/games/{game_id}",
    response_model=GameDetail,
    summary="Get one game",
    description="Returns a game with all moves and evaluations in centipawns from MongoDB. Each call adds one to `view_count` in MongoDB and one to today's Redis sorted set `trending:games:{date}`. If Redis is down the game is still returned. Login is optional: a valid token links the view to the user, a missing or wrong token does not.",
)
def get_game(
    game_id: str,
    background_tasks: BackgroundTasks,
    viewer: dict | None = Depends(get_optional_current_user),
):
    return game_service.get_game(game_id, viewer, background_tasks)


@router.get(
    "/trending-games",
    response_model=TrendingGamesResponse,
    summary="Most viewed games today",
    description="Reads the top 10 of today's (UTC) Redis sorted set `trending:games:{date}`, then loads those games from MongoDB in one query. Answers 503 if Redis is down.",
)
def list_trending_games():
    return game_service.list_trending_games()
