import time

from pymongo import UpdateOne

from app.db.mongo_client import database
from app.importer.game_parsing import build_position_keys_from_moves
from app.importer.game_saver import IMPORT_BATCH_SIZE, delete_database_caches

MISSING_FIELD = {"$exists": False}


def find_database_ids() -> list:
    return [document["_id"] for document in database.game_databases.find({}, {"_id": True})]


def build_key_update(document: dict) -> UpdateOne | None:
    try:
        position_keys = build_position_keys_from_moves(document["moves"])
    except ValueError:
        return None
    return UpdateOne({"_id": document["_id"]}, {"$set": {"position_keys": position_keys}})


def save_updates(updates: list) -> int:
    if updates:
        database.games.bulk_write(updates, ordered=False)
    return len(updates)


def fill_database(database_id: str) -> dict:
    counts = {"filled": 0, "skipped_illegal_moves": 0}
    game_filter = {"database_id": database_id, "position_keys": MISSING_FIELD}
    updates = []
    for document in database.games.find(game_filter, {"moves": True}, batch_size=IMPORT_BATCH_SIZE):
        update = build_key_update(document)
        if update is None:
            counts["skipped_illegal_moves"] += 1
            continue
        updates.append(update)
        if len(updates) == IMPORT_BATCH_SIZE:
            counts["filled"] += save_updates(updates)
            updates = []
    counts["filled"] += save_updates(updates)
    counts["cache_keys_deleted"] = delete_database_caches(database_id)
    return counts


def main() -> None:
    start_time = time.perf_counter()
    for database_id in find_database_ids():
        counts = fill_database(database_id)
        print(f"{database_id}: {counts}", flush=True)
    print(f"Finished in {time.perf_counter() - start_time:.1f} s", flush=True)


if __name__ == "__main__":
    main()
