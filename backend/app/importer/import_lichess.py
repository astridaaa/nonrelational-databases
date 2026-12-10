import os
import sys
import time

from app import settings
from app.db.mongo_client import database, get_time_as_stored_in_mongo
from app.db.neo4j_client import create_neo4j_constraints
from app.db.search_client import create_search_indexes
from app.importer.game_saver import (
    IMPORT_BATCH_SIZE,
    add_to_games_count,
    delete_explorer_cache,
    drop_existing_games,
    index_games_in_search,
    insert_new_games,
    save_opening_moves,
    set_database_status,
)
from app.importer.lichess_games import EVALUATION_MARKER, LICHESS_DATABASE_ID, build_lichess_game_record
from app.importer.lichess_players import (
    index_player_games_in_search,
    index_players_in_search,
    save_player_pairs,
    save_players,
)
from app.importer.lichess_reset import reset_lichess_data
from app.importer.pgn_stream import read_game_texts
from app.services.leaderboard_service import fill_rating_leaderboards

RESET_ARGUMENT = "--reset"
USAGE = "Usage: python -m app.importer.import_lichess FILE.pgn.zst [--reset]"


def start_progress() -> dict:
    return {
        "games_read": 0,
        "games_with_evaluation": 0,
        "games_kept": 0,
        "games_inserted": 0,
        "changed_usernames": set(),
        "stop_reason": None,
        "start_time": time.perf_counter(),
    }


def get_seconds_so_far(progress: dict) -> float:
    return time.perf_counter() - progress["start_time"]


def save_batch(records: list, progress: dict) -> None:
    new_records = insert_new_games(drop_existing_games(records))
    if new_records:
        index_games_in_search(new_records)
        index_player_games_in_search(new_records)
        save_opening_moves(new_records, LICHESS_DATABASE_ID)
        save_player_pairs(new_records)
        progress["changed_usernames"].update(save_players(new_records))
        add_to_games_count(LICHESS_DATABASE_ID, len(new_records))
    progress["games_inserted"] += len(new_records)
    print(
        f"Batch saved: read {progress['games_read']}, kept {progress['games_kept']}, "
        f"inserted {progress['games_inserted']}, {get_seconds_so_far(progress):.1f} s",
        flush=True,
    )


def count_game_read(text: str, progress: dict) -> None:
    progress["games_read"] += 1
    if EVALUATION_MARKER in text:
        progress["games_with_evaluation"] += 1


def import_lichess_games(file_path: str, game_limit: int) -> dict:
    progress = start_progress()
    batch = []
    for text in read_game_texts(file_path, progress):
        if progress["games_kept"] >= game_limit:
            break
        count_game_read(text, progress)
        record = build_lichess_game_record(text)
        if record is not None:
            batch.append(record)
            progress["games_kept"] += 1
        if len(batch) == IMPORT_BATCH_SIZE:
            save_batch(batch, progress)
            batch = []
    if batch:
        save_batch(batch, progress)
    return progress


def start_lichess_database() -> None:
    new_database = {
        "name": "Lichess",
        "source": "lichess",
        "owner_id": None,
        "games_count": 0,
        "created_at": get_time_as_stored_in_mongo(),
    }
    database.game_databases.update_one(
        {"_id": LICHESS_DATABASE_ID},
        {"$set": {"status": "importing"}, "$setOnInsert": new_database},
        upsert=True,
    )


def finish_import(progress: dict) -> None:
    progress["leaderboard_sizes"] = fill_rating_leaderboards()
    progress["players_indexed"] = index_players_in_search(sorted(progress["changed_usernames"]))
    progress["explorer_cache_keys_deleted"] = delete_explorer_cache(LICHESS_DATABASE_ID)


def print_counts(title: str, counts: dict) -> None:
    print(title, flush=True)
    for name, count in counts.items():
        print(f"  {name}: {count}", flush=True)


def build_summary(progress: dict, game_limit: int) -> dict:
    games_read = progress["games_read"]
    evaluation_share = 0
    if games_read:
        evaluation_share = round(100 * progress["games_with_evaluation"] / games_read, 1)
    summary = {
        "games read": games_read,
        "games read with %eval": f"{progress['games_with_evaluation']} ({evaluation_share}%)",
        "games kept": progress["games_kept"],
        "games inserted (new)": progress["games_inserted"],
        "players changed and indexed": progress["players_indexed"],
        "leaderboard sizes": progress["leaderboard_sizes"],
        "explorer cache keys deleted": progress["explorer_cache_keys_deleted"],
        "seconds": round(get_seconds_so_far(progress), 1),
    }
    if progress["games_kept"] < game_limit:
        summary["note"] = f"the file ended before {game_limit} games were kept, after {games_read} games read"
    if progress["stop_reason"]:
        summary["stop reason"] = progress["stop_reason"]
    return summary


def run_import(file_path: str, is_reset: bool) -> None:
    create_neo4j_constraints()
    create_search_indexes()
    if is_reset:
        print_counts("Deleted Lichess data:", reset_lichess_data())
    start_lichess_database()
    try:
        progress = import_lichess_games(file_path, settings.IMPORT_GAME_LIMIT)
        finish_import(progress)
    except BaseException:
        set_database_status(LICHESS_DATABASE_ID, "failed")
        raise
    set_database_status(LICHESS_DATABASE_ID, "ready")
    print_counts("Import finished:", build_summary(progress, settings.IMPORT_GAME_LIMIT))


def main() -> None:
    arguments = sys.argv[1:]
    file_paths = [argument for argument in arguments if argument != RESET_ARGUMENT]
    if len(file_paths) != 1:
        sys.exit(USAGE)
    if not os.path.isfile(file_paths[0]):
        sys.exit(f"File not found: {file_paths[0]}")
    print(f"Importing at most {settings.IMPORT_GAME_LIMIT} games from {file_paths[0]}", flush=True)
    run_import(file_paths[0], RESET_ARGUMENT in arguments)


if __name__ == "__main__":
    main()
