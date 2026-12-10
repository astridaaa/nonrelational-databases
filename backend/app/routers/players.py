from fastapi import APIRouter, Depends, Path

from app.models.common import PageSettings
from app.models.games import GameListResponse
from app.models.players import PlayerResponse, PlayerStatisticsResponse
from app.page_settings import get_page_settings
from app.services import player_service

router = APIRouter(tags=["Players"])

USERNAME_MAX_LENGTH = 100


@router.get(
    "/players/{username}",
    response_model=PlayerResponse,
    summary="Get one player",
    description=(
        "Reads the player document from MongoDB `players` by its `_id` (the Lichess username, case matters): "
        "the rating for each speed the player has played (`bullet`, `blitz`, `rapid`, `classical`) and "
        "`games_count`, the number of imported games. An unknown player answers 404."
    ),
)
def get_player(username: str = Path(max_length=USERNAME_MAX_LENGTH)):
    return player_service.get_player(username)


@router.get(
    "/players/{username}/games",
    response_model=GameListResponse,
    summary="Games of one player",
    description=(
        "Pages through the player's games, newest first. Elasticsearch `player_games` finds the game ids "
        "(a `term` filter on `player`, sorted by `played_at` and then `game_id`), then MongoDB loads those games "
        "in one `$in` query, in the same order. Items have the fields of the games list. "
        "An unknown player answers an empty page. `page * page_size` above 10000 answers 400."
    ),
)
def list_player_games(
    username: str = Path(max_length=USERNAME_MAX_LENGTH),
    page_settings: PageSettings = Depends(get_page_settings),
):
    return player_service.list_player_games(username, page_settings)


@router.get(
    "/players/{username}/statistics",
    response_model=PlayerStatisticsResponse,
    summary="Statistics of one player",
    description=(
        "One Elasticsearch request on `player_games` with a `term` filter on `player` and aggregations: "
        "games per speed, wins, draws and losses, average accuracy (and the number of games that have one) and "
        "average game length in moves (`ply_count / 2`). "
        "Cached in Redis for 5 minutes under `cache:player:{username}`, so `X-Cache` shows MISS and then HIT; "
        "if Redis is down the answer comes without the cache. An unknown player answers zeros."
    ),
)
def get_player_statistics(username: str = Path(max_length=USERNAME_MAX_LENGTH)):
    return player_service.get_player_statistics(username)
