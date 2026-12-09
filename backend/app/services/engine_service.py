import json
import threading
import time

import chess
import chess.engine
from fastapi import HTTPException
from redis.exceptions import RedisError

from app import settings, trace
from app.db.redis_client import redis_client

ENGINE_SECONDS = 0.2
EVALUATION_CACHE_SECONDS = 7 * 24 * 60 * 60
ENGINE_PROCESS_LIMIT = 4
ENGINE_WAIT_SECONDS = 10

engine_slots = threading.Semaphore(ENGINE_PROCESS_LIMIT)


def build_invalid_fen_error() -> HTTPException:
    return HTTPException(status_code=400, detail="Invalid FEN")


def read_board_from_fen(fen: str) -> chess.Board:
    try:
        board = chess.Board(fen)
    except ValueError:
        raise build_invalid_fen_error()
    if not board.is_valid():
        raise build_invalid_fen_error()
    return board


def build_evaluation_cache_key(position_key: str) -> str:
    return f"cache:evaluation:{position_key}"


def read_cached_evaluation(position_key: str) -> dict | None:
    start_time = time.perf_counter()
    try:
        cached_text = redis_client.get(build_evaluation_cache_key(position_key))
    finally:
        trace.record_database_call("redis", trace.get_elapsed_milliseconds(start_time))
    if cached_text is None:
        return None
    return json.loads(cached_text)


def save_evaluation_to_cache(position_key: str, evaluation: dict) -> None:
    start_time = time.perf_counter()
    try:
        cache_key = build_evaluation_cache_key(position_key)
        redis_client.set(cache_key, json.dumps(evaluation), ex=EVALUATION_CACHE_SECONDS)
    except RedisError:
        return None
    finally:
        trace.record_database_call("redis", trace.get_elapsed_milliseconds(start_time))


def build_evaluation_from_score(score: chess.engine.Score) -> dict:
    if score.is_mate():
        return {"centipawns": None, "mate_in": score.mate()}
    return {"centipawns": score.score(), "mate_in": None}


def run_engine(board: chess.Board) -> dict:
    try:
        with chess.engine.SimpleEngine.popen_uci(settings.STOCKFISH_PATH) as engine:
            info = engine.analyse(board, chess.engine.Limit(time=ENGINE_SECONDS))
    except (chess.engine.EngineError, OSError):
        raise HTTPException(status_code=503, detail="The chess engine is not available right now")
    return build_evaluation_from_score(info["score"].white())


def analyse_with_engine(board: chess.Board) -> dict:
    start_time = time.perf_counter()
    is_slot_free = engine_slots.acquire(timeout=ENGINE_WAIT_SECONDS)
    if not is_slot_free:
        trace.record_database_call("stockfish", trace.get_elapsed_milliseconds(start_time))
        raise HTTPException(status_code=503, detail="The chess engine is busy, please try again")
    try:
        return run_engine(board)
    finally:
        engine_slots.release()
        trace.record_database_call("stockfish", trace.get_elapsed_milliseconds(start_time))


def get_position_evaluation(fen: str) -> dict:
    board = read_board_from_fen(fen)
    if board.is_checkmate():
        return {"centipawns": None, "mate_in": 0}
    if board.is_game_over():
        return {"centipawns": 0, "mate_in": None}
    position_key = board.epd()
    try:
        cached_evaluation = read_cached_evaluation(position_key)
    except RedisError:
        return analyse_with_engine(board)
    trace.record_cache_result(cached_evaluation is not None)
    if cached_evaluation is not None:
        return cached_evaluation
    evaluation = analyse_with_engine(board)
    save_evaluation_to_cache(position_key, evaluation)
    return evaluation
