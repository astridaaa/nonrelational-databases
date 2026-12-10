from collections.abc import Iterator

from pymongo.cursor import Cursor

from app.db.mongo_client import database
from app.db.search_client import INDEX_FIELDS, create_search_index, index_admin_client
from app.importer.game_saver import index_games_in_search, send_to_search
from app.importer.lichess_players import build_player_action, index_player_games_in_search
from app.services.search_index_service import build_search_club, build_search_note, build_search_user

REINDEX_BATCH_SIZE = 1000
LICHESS_DATABASE_ID = "lichess"
COLORS_PER_GAME = 2
GAME_FIELDS = [
    "database_id", "white", "black", "result", "eco_code", "opening_name",
    "speed", "played_at", "ply_count", "moves", "accuracy",
]


def recreate_search_index(index_name: str) -> None:
    index_admin_client.indices.delete(index=index_name, ignore_unavailable=True)
    create_search_index(index_name, INDEX_FIELDS[index_name])


def read_in_batches(cursor: Cursor) -> Iterator[list]:
    batch = []
    for document in cursor.batch_size(REINDEX_BATCH_SIZE):
        batch.append(document)
        if len(batch) == REINDEX_BATCH_SIZE:
            yield batch
            batch = []
    if batch:
        yield batch


def wrap_as_records(documents: list) -> list:
    return [{"document": document} for document in documents]


def build_actions(index_name: str, documents: list, build_source) -> list:
    actions = []
    for document in documents:
        actions.append({"_index": index_name, "_id": str(document["_id"]), "_source": build_source(document)})
    return actions


def reindex_games() -> int:
    for documents in read_in_batches(database.games.find({}, GAME_FIELDS)):
        index_games_in_search(wrap_as_records(documents))
    return database.games.estimated_document_count()


def reindex_player_games() -> int:
    lichess_filter = {"database_id": LICHESS_DATABASE_ID}
    for documents in read_in_batches(database.games.find(lichess_filter, GAME_FIELDS)):
        index_player_games_in_search(wrap_as_records(documents))
    return database.games.count_documents(lichess_filter) * COLORS_PER_GAME


def reindex_players() -> int:
    for documents in read_in_batches(database.players.find({}, ["ratings", "games_count"])):
        send_to_search([build_player_action(document) for document in documents])
    return database.players.estimated_document_count()


def reindex_users() -> int:
    for documents in read_in_batches(database.users.find({}, ["username", "display_name"])):
        send_to_search(build_actions("users", documents, build_search_user))
    return database.users.estimated_document_count()


def reindex_clubs() -> int:
    public_filter = {"visibility": "public"}
    for documents in read_in_batches(database.clubs.find(public_filter, ["name", "description"])):
        send_to_search(build_actions("clubs", documents, build_search_club))
    return database.clubs.count_documents(public_filter)


def reindex_notes() -> int:
    note_fields = ["text", "game_id", "author_username", "created_at"]
    for documents in read_in_batches(database.notes.find({}, note_fields)):
        send_to_search(build_actions("notes", documents, build_search_note))
    return database.notes.estimated_document_count()


REINDEX_STEPS = {
    "games": reindex_games,
    "player_games": reindex_player_games,
    "players": reindex_players,
    "users": reindex_users,
    "clubs": reindex_clubs,
    "notes": reindex_notes,
}


def reindex_one(index_name: str) -> None:
    recreate_search_index(index_name)
    mongo_count = REINDEX_STEPS[index_name]()
    index_admin_client.indices.refresh(index=index_name)
    search_count = index_admin_client.count(index=index_name)["count"]
    print(f"{index_name}: {search_count} in Elasticsearch, {mongo_count} in MongoDB")


def reindex_all() -> None:
    for index_name in REINDEX_STEPS:
        reindex_one(index_name)


if __name__ == "__main__":
    reindex_all()
