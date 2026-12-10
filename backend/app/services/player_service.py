from fastapi import HTTPException
from redis.exceptions import RedisError

from app import trace
from app.db.mongo_client import database
from app.db.neo4j_client import run_neo4j_query
from app.db.search_client import search_client
from app.models.common import SPEED_NAMES, PageSettings
from app.page_settings import build_page, count_skipped_items
from app.services.cache_service import read_cached_answer, save_answer_to_cache
from app.services.game_service import build_game_summary, find_games_by_ids
from app.services.report_service import OUTCOME_NAMES, count_outcomes
from app.services.search_service import check_search_window

PLAYER_CACHE_SECONDS = 300
PLAYER_PATH_STEP_LIMIT = 6
PLAYER_PATH_QUERY = f"""
MATCH path = shortestPath((a:Player {{username: $start_player}})-[:PLAYED_AGAINST*..{PLAYER_PATH_STEP_LIMIT}]-(b:Player {{username: $end_player}}))
RETURN [node IN nodes(path) | node.username] AS usernames,
       [pair IN relationships(path) | pair.games] AS step_games
"""
FIND_PLAYERS_QUERY = """
MATCH (player:Player) WHERE player.username IN $usernames
RETURN player.username AS username
"""
NEWEST_PLAYER_GAMES_FIRST = [
    {"played_at": {"order": "desc", "missing": "_last"}},
    {"game_id": {"order": "desc"}},
]


def build_player_filter(username: str) -> dict:
    return {"bool": {"filter": [{"term": {"player": username}}]}}


def get_player(username: str) -> dict:
    with trace.measure_database_call("mongo"):
        document = database.players.find_one({"_id": username}, {"ratings": True, "games_count": True})
    if document is None:
        raise HTTPException(status_code=404, detail="Player not found")
    ratings = document.get("ratings") or {}
    known_ratings = {}
    for speed in SPEED_NAMES:
        if ratings.get(speed) is not None:
            known_ratings[speed] = ratings[speed]
    return {"username": document["_id"], "ratings": known_ratings, "games_count": document.get("games_count", 0)}


def find_player_game_ids(username: str, page_settings: PageSettings) -> dict:
    body = {
        "query": build_player_filter(username),
        "from": count_skipped_items(page_settings),
        "size": page_settings.page_size,
        "_source": ["game_id"],
        "sort": NEWEST_PLAYER_GAMES_FIRST,
        "track_total_hits": True,
    }
    with trace.measure_database_call("elasticsearch"):
        response = search_client.search(index="player_games", body=body)
    game_ids = [hit["_source"]["game_id"] for hit in response["hits"]["hits"]]
    return {"game_ids": game_ids, "total": response["hits"]["total"]["value"]}


def list_player_games(username: str, page_settings: PageSettings) -> dict:
    check_search_window(page_settings)
    found = find_player_game_ids(username, page_settings)
    games_by_id = {}
    if found["game_ids"]:
        games_by_id = find_games_by_ids(found["game_ids"])
    items = []
    for game_id in found["game_ids"]:
        if game_id in games_by_id:
            items.append(build_game_summary(games_by_id[game_id]))
    return build_page(items, found["total"], page_settings)


def build_statistics_body(username: str) -> dict:
    aggregations = {
        "speeds": {"terms": {"field": "speed", "size": len(SPEED_NAMES)}},
        "outcomes": {"terms": {"field": "outcome", "size": len(OUTCOME_NAMES)}},
        "average_accuracy": {"avg": {"field": "accuracy"}},
        "games_with_accuracy": {"value_count": {"field": "accuracy"}},
        "average_ply_count": {"avg": {"field": "ply_count"}},
    }
    return {"size": 0, "track_total_hits": True, "query": build_player_filter(username), "aggs": aggregations}


def divide_and_round(value: float | None, divisor: float) -> float | None:
    if value is None:
        return None
    return round(value / divisor, 1)


def build_player_statistics(username: str, response: dict) -> dict:
    aggregations = response["aggregations"]
    counts = count_outcomes(aggregations["outcomes"]["buckets"])
    games_by_speed = {}
    for bucket in aggregations["speeds"]["buckets"]:
        games_by_speed[bucket["key"]] = bucket["doc_count"]
    return {
        "username": username,
        "games": response["hits"]["total"]["value"],
        "games_by_speed": games_by_speed,
        "wins": counts["win"],
        "draws": counts["draw"],
        "losses": counts["loss"],
        "average_accuracy": divide_and_round(aggregations["average_accuracy"]["value"], 1),
        "games_with_accuracy": aggregations["games_with_accuracy"]["value"],
        "average_moves": divide_and_round(aggregations["average_ply_count"]["value"], 2),
    }


def find_player_statistics(username: str) -> dict:
    with trace.measure_database_call("elasticsearch"):
        response = search_client.search(index="player_games", body=build_statistics_body(username))
    return build_player_statistics(username, response)


def get_player_statistics(username: str) -> dict:
    cache_key = f"cache:player:{username}"
    try:
        cached_answer = read_cached_answer(cache_key)
    except RedisError:
        return find_player_statistics(username)
    trace.record_cache_result(cached_answer is not None)
    if cached_answer is not None:
        return cached_answer
    answer = find_player_statistics(username)
    save_answer_to_cache(cache_key, answer, PLAYER_CACHE_SECONDS)
    return answer


def check_players_exist(usernames: list[str]) -> None:
    records = run_neo4j_query(FIND_PLAYERS_QUERY, {"usernames": usernames})
    found_usernames = [record["username"] for record in records]
    for username in usernames:
        if username not in found_usernames:
            raise HTTPException(status_code=404, detail=f"Player not found: {username}")


def build_player_path(usernames: list[str], step_games: list[int]) -> dict:
    steps = []
    for index, games in enumerate(step_games):
        steps.append({"first_player": usernames[index], "second_player": usernames[index + 1], "games": games})
    return {"players": usernames, "steps": steps, "message": None}


def get_player_path(start_player: str, end_player: str) -> dict:
    if start_player == end_player:
        raise HTTPException(status_code=400, detail="Choose two different players")
    parameters = {"start_player": start_player, "end_player": end_player}
    records = run_neo4j_query(PLAYER_PATH_QUERY, parameters)
    if records:
        return build_player_path(records[0]["usernames"], records[0]["step_games"])
    check_players_exist([start_player, end_player])
    message = f"No path of at most {PLAYER_PATH_STEP_LIMIT} steps between {start_player} and {end_player}"
    return {"players": [], "steps": [], "message": message}
