from pymongo import UpdateOne

from app.db.mongo_client import database
from app.db.neo4j_client import run_neo4j_query
from app.importer.game_saver import IMPORT_BATCH_SIZE, send_to_search

COLORS = {"white": "black", "black": "white"}
DRAW_RESULT = "1/2-1/2"
WINNING_RESULTS = {"white": "1-0", "black": "0-1"}

SAVE_PLAYER_PAIRS_QUERY = """
UNWIND $rows AS row
MERGE (first:Player {username: row.first_username})
MERGE (second:Player {username: row.second_username})
MERGE (first)-[pair:PLAYED_AGAINST]->(second)
ON CREATE SET pair.games = 0
SET pair.games = pair.games + row.games
"""


def find_outcome(result: str, color: str) -> str:
    if result == DRAW_RESULT:
        return "draw"
    if result == WINNING_RESULTS[color]:
        return "win"
    return "loss"


def build_player_game(document: dict, color: str) -> dict:
    accuracy = document["accuracy"] or {}
    return {
        "database_id": document["database_id"],
        "game_id": document["_id"],
        "player": document[color]["username"],
        "color": color,
        "opponent": document[COLORS[color]]["username"],
        "outcome": find_outcome(document["result"], color),
        "opening_name": document["opening_name"],
        "eco_code": document["eco_code"],
        "rating": document[color]["rating"],
        "ply_count": document["ply_count"],
        "accuracy": accuracy.get(color),
        "speed": document["speed"],
        "played_at": document["played_at"],
    }


def index_player_games_in_search(records: list) -> None:
    actions = []
    for record in records:
        document = record["document"]
        for color in COLORS:
            source = build_player_game(document, color)
            actions.append({"_index": "player_games", "_id": f"{document['_id']}_{color}", "_source": source})
    send_to_search(actions)


def count_player_pairs(records: list) -> list:
    counts = {}
    for record in records:
        document = record["document"]
        pair = tuple(sorted([document["white"]["username"], document["black"]["username"]]))
        counts[pair] = counts.get(pair, 0) + 1
    rows = []
    for (first_username, second_username), games in counts.items():
        rows.append({"first_username": first_username, "second_username": second_username, "games": games})
    return rows


def save_player_pairs(records: list) -> int:
    rows = count_player_pairs(records)
    run_neo4j_query(SAVE_PLAYER_PAIRS_QUERY, {"rows": rows})
    return len(rows)


def add_player_game(changes: dict, player: dict, speed: str) -> None:
    username = player["username"]
    if username not in changes:
        changes[username] = {"games_count": 0, "rating_fields": {}}
    changes[username]["games_count"] += 1
    changes[username]["rating_fields"][f"ratings.{speed}"] = player["rating"]


def collect_player_changes(records: list) -> dict:
    changes = {}
    for record in records:
        document = record["document"]
        for color in COLORS:
            add_player_game(changes, document[color], document["speed"])
    return changes


def save_players(records: list) -> list:
    changes = collect_player_changes(records)
    operations = []
    for username, change in changes.items():
        update = {"$inc": {"games_count": change["games_count"]}, "$set": change["rating_fields"]}
        operations.append(UpdateOne({"_id": username}, update, upsert=True))
    if operations:
        database.players.bulk_write(operations, ordered=False)
    return list(changes)


def build_player_action(document: dict) -> dict:
    source = {
        "username": document["_id"],
        "ratings": document.get("ratings", {}),
        "games_count": document.get("games_count", 0),
    }
    return {"_index": "players", "_id": document["_id"], "_source": source}


def index_players_in_search(usernames: list) -> int:
    for start in range(0, len(usernames), IMPORT_BATCH_SIZE):
        part = usernames[start:start + IMPORT_BATCH_SIZE]
        documents = database.players.find({"_id": {"$in": part}}, {"ratings": True, "games_count": True})
        send_to_search([build_player_action(document) for document in documents])
    return len(usernames)
