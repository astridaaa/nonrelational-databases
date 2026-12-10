from fastapi import APIRouter, BackgroundTasks, Depends

from app.current_user import get_optional_current_user
from app.models.openings import ExplorerResponse
from app.services import opening_service

router = APIRouter(tags=["Openings"])


@router.get(
    "/openings/explorer",
    response_model=ExplorerResponse,
    summary="Opening explorer for one position",
    description=(
        "Shows what was played from the position `fen` in the game database `database_id`. "
        "The position key is `chess.Board(fen).epd()`, so move counters do not matter. "
        "The follow-ups are the Neo4j `MOVE` relationships of that database from the `Position` node, "
        "most played first. `total_games`, `white_wins`, `draws` and `black_wins` add up every follow-up, "
        "while `moves` holds only the 12 most played, each with `next_fen` (the next position key followed by ` 0 1`). "
        "The opening graph covers every move of every imported game. A position no game reached, and a database "
        "without an opening graph, answer zeros and an empty `moves` list. "
        "Answers are cached in Redis for 1 hour under `cache:opening:{database_id}:{position_key}`, so `X-Cache` "
        "shows MISS and then HIT; if Redis is down the answer comes without the cache. "
        "Login is optional: a valid token links the `opening_explore` event to the user. "
        "An invalid `fen` answers 400, an unknown `database_id` 404."
    ),
)
def get_opening_explorer(
    fen: str,
    database_id: str,
    background_tasks: BackgroundTasks,
    current_user: dict | None = Depends(get_optional_current_user),
):
    return opening_service.explore_position(fen, database_id, current_user, background_tasks)
