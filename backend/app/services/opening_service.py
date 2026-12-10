import json

from fastapi import BackgroundTasks
from redis.exceptions import RedisError

from app import trace
from app.db.neo4j_client import run_neo4j_query
from app.db.redis_client import redis_client
from app.services.engine_service import read_board_from_fen
from app.services.event_service import record_event
from app.services.game_database_service import check_game_database_exists

OPENING_CACHE_SECONDS = 3600
EXPLORER_MOVE_LIMIT = 12
NEXT_FEN_SUFFIX = " 0 1"

EXPLORER_QUERY = """
MATCH (:Position {key: $position_key})-[move:MOVE {database_id: $database_id}]->(next:Position)
RETURN move.san AS san, move.games AS games, move.white_wins AS white_wins,
       move.draws AS draws, move.black_wins AS black_wins, next.key AS next_key
ORDER BY games DESC, san
"""


def build_opening_cache_key(database_id: str, position_key: str) -> str:
    return f"cache:opening:{database_id}:{position_key}"


def read_cached_explorer(cache_key: str) -> dict | None:
    with trace.measure_database_call("redis"):
        cached_text = redis_client.get(cache_key)
    if cached_text is None:
        return None
    return json.loads(cached_text)


def save_explorer_to_cache(cache_key: str, explorer: dict) -> None:
    try:
        with trace.measure_database_call("redis"):
            redis_client.set(cache_key, json.dumps(explorer), ex=OPENING_CACHE_SECONDS)
    except RedisError:
        return None


def build_explorer_move(follow_up: dict) -> dict:
    return {
        "san": follow_up["san"],
        "games": follow_up["games"],
        "white_wins": follow_up["white_wins"],
        "draws": follow_up["draws"],
        "black_wins": follow_up["black_wins"],
        "next_fen": follow_up["next_key"] + NEXT_FEN_SUFFIX,
    }


def build_explorer_answer(follow_ups: list) -> dict:
    answer = {"total_games": 0, "white_wins": 0, "draws": 0, "black_wins": 0}
    for follow_up in follow_ups:
        answer["total_games"] += follow_up["games"]
        answer["white_wins"] += follow_up["white_wins"]
        answer["draws"] += follow_up["draws"]
        answer["black_wins"] += follow_up["black_wins"]
    answer["moves"] = [build_explorer_move(follow_up) for follow_up in follow_ups[:EXPLORER_MOVE_LIMIT]]
    return answer


def find_explorer_answer(database_id: str, position_key: str) -> dict:
    check_game_database_exists(database_id)
    parameters = {"position_key": position_key, "database_id": database_id}
    follow_ups = run_neo4j_query(EXPLORER_QUERY, parameters)
    return build_explorer_answer(follow_ups)


def find_explorer_answer_with_cache(database_id: str, position_key: str) -> dict:
    cache_key = build_opening_cache_key(database_id, position_key)
    try:
        cached_answer = read_cached_explorer(cache_key)
    except RedisError:
        return find_explorer_answer(database_id, position_key)
    trace.record_cache_result(cached_answer is not None)
    if cached_answer is not None:
        return cached_answer
    answer = find_explorer_answer(database_id, position_key)
    save_explorer_to_cache(cache_key, answer)
    return answer


def explore_position(fen: str, database_id: str, explorer: dict | None, background_tasks: BackgroundTasks) -> dict:
    position_key = read_board_from_fen(fen).epd()
    answer = find_explorer_answer_with_cache(database_id, position_key)
    explorer_id = None
    if explorer is not None:
        explorer_id = explorer["id"]
    background_tasks.add_task(record_event, "opening_explore", explorer_id, "position", position_key)
    return answer
