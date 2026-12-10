from fastapi import APIRouter, Depends

from app.models.common import PageSettings
from app.models.position_games import PositionGameListResponse
from app.page_settings import get_page_settings
from app.services import position_game_service

router = APIRouter(tags=["Games"])


@router.get(
    "/position-games",
    response_model=PositionGameListResponse,
    summary="Games that reached a position",
    description=(
        "Lists the games of the game database `database_id` that reached the position `fen` at any point, "
        "whatever the move order, newest first (games without a date last). "
        "Each game in MongoDB keeps `position_keys`: one number per position, the Zobrist hash of the board "
        "(`chess.polyglot.zobrist_hash`, as a signed 64-bit number), starting position first, so the array index "
        "is the half-move. One `find` on the index `database_id` + `position_keys` + `played_at` + `_id` reads "
        "the page and `count_documents` the total. `ply` is the first half-move at which the game reached the "
        "position, so `#/game/{id}/{ply}` opens the game there. Move counters do not matter. "
        "Answers are cached in Redis for 5 minutes under "
        "`cache:position_games:{database_id}:{position_key}:{page}:{page_size}` and deleted after every import "
        "into that database. Errors: 400 invalid `fen` or `page` times `page_size` over 10000, "
        "404 unknown `database_id`."
    ),
)
def list_position_games(fen: str, database_id: str, page_settings: PageSettings = Depends(get_page_settings)):
    return position_game_service.list_position_games(fen, database_id, page_settings)
