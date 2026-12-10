from fastapi import APIRouter, BackgroundTasks, Depends, UploadFile

from app.current_user import get_current_user
from app.models.game_databases import GameDatabase, GameDatabaseCreate, GameDatabaseListResponse
from app.services import game_database_service, pgn_upload_service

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


@router.post(
    "/game-databases",
    status_code=201,
    response_model=GameDatabase,
    summary="Create a game database",
    description=(
        "Creates an empty game database in MongoDB `game_databases` with `source` `upload`, owned by you. "
        "The name is 1 to 60 characters (400 otherwise). Everyone can see and explore it, only you can add games. "
        "Login required."
    ),
)
def create_game_database(new_database: GameDatabaseCreate, current_user: dict = Depends(get_current_user)):
    return game_database_service.create_game_database(new_database.name, current_user)


@router.post(
    "/game-databases/{database_id}/pgn-uploads",
    status_code=202,
    response_model=GameDatabase,
    summary="Upload a PGN file into your game database",
    description=(
        "Send a `.pgn` file of at most 5 MB as the form field `file`. Answers 202 at once with the database in status "
        "`importing` and imports in the background; read `GET /game-databases` until it is `ready` or `failed`. "
        "Only the first 2000 games are read. A game needs a result, at least 10 half-moves and only legal moves, "
        "other games are skipped. Games already in this database are not added or counted again. "
        "Games are saved in MongoDB, indexed in Elasticsearch and all their moves are counted in the Neo4j opening graph. "
        "Errors: 400 built-in database or not a `.pgn` file, 401 not logged in, 403 not the owner, "
        "404 unknown database, 409 an import is already running (Redis lock), 413 file too large."
    ),
)
def upload_pgn_file(
    database_id: str,
    file: UploadFile,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
):
    return pgn_upload_service.start_pgn_upload(database_id, file, current_user, background_tasks)
