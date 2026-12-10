from fastapi import APIRouter

from app.models.game_databases import GameDatabaseListResponse
from app.services import game_database_service

router = APIRouter(tags=["Game databases"])


@router.get(
    "/game-databases",
    response_model=GameDatabaseListResponse,
    summary="List game databases",
    description=(
        "Returns every game database from MongoDB `game_databases`, ordered by id: the built-in `lichess` and "
        "`masters` and the databases users created. `status` is `importing`, `ready` or `failed`, and "
        "`games_count` is the number of games imported so far. The analysis board lets the user choose one of them."
    ),
)
def list_game_databases():
    return game_database_service.list_game_databases()
