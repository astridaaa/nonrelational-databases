from elasticsearch import helpers
from pymongo.errors import BulkWriteError

from app.db.mongo_client import database
from app.db.neo4j_client import run_neo4j_query
from app.db.redis_client import redis_client
from app.db.search_client import search_client

IMPORT_BATCH_SIZE = 1000
IMPORT_SEARCH_TIMEOUT_SECONDS = 120
IMPORT_SEARCH_RETRY_COUNT = 3
OPENING_ROWS_PER_QUERY = 5000
DUPLICATE_KEY_CODE = 11000
REDIS_SCAN_COUNT = 1000
RESULT_COUNTERS = {"1-0": "white_wins", "1/2-1/2": "draws", "0-1": "black_wins"}
DATABASE_CACHE_PATTERNS = ["cache:opening:{database_id}:*", "cache:position_games:{database_id}:*"]

import_search_client = search_client.options(
    request_timeout=IMPORT_SEARCH_TIMEOUT_SECONDS,
    max_retries=IMPORT_SEARCH_RETRY_COUNT,
)

SAVE_OPENING_MOVES_QUERY = """
UNWIND $rows AS row
MERGE (start:Position {key: row.from_key})
MERGE (next:Position {key: row.to_key})
MERGE (start)-[move:MOVE {database_id: $database_id, san: row.san}]->(next)
ON CREATE SET move.games = 0, move.white_wins = 0, move.draws = 0, move.black_wins = 0
SET move.games = move.games + row.games,
    move.white_wins = move.white_wins + row.white_wins,
    move.draws = move.draws + row.draws,
    move.black_wins = move.black_wins + row.black_wins
"""


def drop_existing_games(records: list) -> list:
    game_ids = [record["document"]["_id"] for record in records]
    found = database.games.find({"_id": {"$in": game_ids}}, {"_id": True})
    existing_ids = {document["_id"] for document in found}
    return [record for record in records if record["document"]["_id"] not in existing_ids]


def find_refused_positions(error: BulkWriteError) -> set:
    refused_positions = set()
    for write_error in error.details["writeErrors"]:
        if write_error["code"] != DUPLICATE_KEY_CODE:
            raise error
        refused_positions.add(write_error["index"])
    return refused_positions


def insert_new_games(records: list) -> list:
    if not records:
        return []
    try:
        database.games.insert_many([record["document"] for record in records], ordered=False)
    except BulkWriteError as error:
        refused_positions = find_refused_positions(error)
        return [record for position, record in enumerate(records) if position not in refused_positions]
    return records


def send_to_search(actions: list) -> None:
    if not actions:
        return
    helpers.bulk(import_search_client, actions, chunk_size=len(actions))


def build_search_game(document: dict) -> dict:
    return {
        "database_id": document["database_id"],
        "white": document["white"]["username"],
        "black": document["black"]["username"],
        "white_rating": document["white"]["rating"],
        "black_rating": document["black"]["rating"],
        "result": document["result"],
        "eco_code": document["eco_code"],
        "opening_name": document["opening_name"],
        "speed": document["speed"],
        "played_at": document["played_at"],
        "ply_count": document["ply_count"],
        "moves": " ".join(document["moves"]),
    }


def index_games_in_search(records: list) -> None:
    actions = []
    for record in records:
        document = record["document"]
        actions.append({"_index": "games", "_id": document["_id"], "_source": build_search_game(document)})
    send_to_search(actions)


def add_game_to_move(counts: dict, step: tuple, result: str) -> None:
    if step not in counts:
        counts[step] = {"games": 0, "white_wins": 0, "draws": 0, "black_wins": 0}
    counts[step]["games"] += 1
    counts[step][RESULT_COUNTERS[result]] += 1


def count_opening_moves(records: list) -> dict:
    counts = {}
    for record in records:
        for step in set(record["opening_steps"]):
            add_game_to_move(counts, step, record["document"]["result"])
    return counts


def build_opening_rows(counts: dict) -> list:
    rows = []
    for (from_key, san, to_key), totals in counts.items():
        row = {"from_key": from_key, "san": san, "to_key": to_key}
        row.update(totals)
        rows.append(row)
    return rows


def save_opening_moves(records: list, database_id: str) -> int:
    rows = build_opening_rows(count_opening_moves(records))
    for start in range(0, len(rows), OPENING_ROWS_PER_QUERY):
        part = rows[start:start + OPENING_ROWS_PER_QUERY]
        run_neo4j_query(SAVE_OPENING_MOVES_QUERY, {"rows": part, "database_id": database_id})
    return len(rows)


def add_to_games_count(database_id: str, game_count: int) -> None:
    database.game_databases.update_one({"_id": database_id}, {"$inc": {"games_count": game_count}})


def add_new_games_to_database(records: list, database_id: str) -> None:
    index_games_in_search(records)
    save_opening_moves(records, database_id)
    add_to_games_count(database_id, len(records))


def remove_unfinished_games(records: list) -> None:
    game_ids = [record["document"]["_id"] for record in records]
    database.games.delete_many({"_id": {"$in": game_ids}})
    import_search_client.delete_by_query(index="games", query={"ids": {"values": game_ids}}, conflicts="proceed")


def set_database_status(database_id: str, status: str) -> None:
    database.game_databases.update_one({"_id": database_id}, {"$set": {"status": status}})


def delete_cache_keys(pattern: str) -> int:
    cache_keys = list(redis_client.scan_iter(match=pattern, count=REDIS_SCAN_COUNT))
    for start in range(0, len(cache_keys), REDIS_SCAN_COUNT):
        redis_client.delete(*cache_keys[start:start + REDIS_SCAN_COUNT])
    return len(cache_keys)


def delete_database_caches(database_id: str) -> int:
    deleted_count = 0
    for pattern in DATABASE_CACHE_PATTERNS:
        deleted_count += delete_cache_keys(pattern.format(database_id=database_id))
    return deleted_count
