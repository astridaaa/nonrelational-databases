import hashlib
import io
import json
from collections.abc import Iterator
from datetime import datetime, timezone

import chess.pgn

from app.importer.accuracy import compute_accuracy
from app.importer.game_parsing import (
    FINISHED_RESULTS,
    build_opening_steps,
    read_evaluations,
    read_games,
    read_moves_and_positions,
    read_optional_header,
    read_optional_number,
    read_played_at,
)
from app.importer.lichess_games import MIN_PLY_COUNT, find_speed
from app.importer.pgn_stream import split_game_texts
from app.models.common import SPEED_NAMES

STANDARD_VARIANT = "chess"
UNKNOWN_PLAYER_NAME = "unknown"
PGN_DATE_FORMAT = "%Y.%m.%d"
HEADER_LENGTH_LIMIT = 200
HIGHEST_RATING = 4000
LARGEST_RATING_CHANGE = 1000


def read_uploaded_games(content: bytes) -> Iterator[chess.pgn.Game]:
    text = content.decode("utf-8-sig", errors="replace")
    for game_text in split_game_texts(io.StringIO(text, newline=None)):
        yield from read_games(game_text)


def is_playable_game(game: chess.pgn.Game) -> bool:
    if game.errors or game.headers.get("Result") not in FINISHED_RESULTS:
        return False
    board = game.board()
    if board.uci_variant != STANDARD_VARIANT or not board.is_valid():
        return False
    return all(game.mainline_moves())


def read_short_header(headers: chess.pgn.Headers, name: str) -> str | None:
    value = read_optional_header(headers, name)
    if value is None:
        return None
    return value[:HEADER_LENGTH_LIMIT]


def read_limited_number(headers: chess.pgn.Headers, name: str, lowest: int, highest: int) -> int | None:
    number = read_optional_number(headers, name)
    if number is None or number < lowest or number > highest:
        return None
    return number


def read_uploaded_player(headers: chess.pgn.Headers, color_name: str) -> dict:
    rating_change_name = f"{color_name}RatingDiff"
    return {
        "username": read_short_header(headers, color_name) or UNKNOWN_PLAYER_NAME,
        "rating": read_limited_number(headers, f"{color_name}Elo", 1, HIGHEST_RATING),
        "rating_change": read_limited_number(headers, rating_change_name, -LARGEST_RATING_CHANGE, LARGEST_RATING_CHANGE),
    }


def read_uploaded_date(headers: chess.pgn.Headers) -> datetime | None:
    played_at = read_played_at(headers)
    if played_at is not None:
        return played_at
    try:
        played_at = datetime.strptime(headers.get("Date", "?"), PGN_DATE_FORMAT)
    except ValueError:
        return None
    return played_at.replace(tzinfo=timezone.utc)


def read_uploaded_speed(headers: chess.pgn.Headers) -> str | None:
    speed = find_speed(headers.get("TimeControl", "-"))
    if speed not in SPEED_NAMES:
        return None
    return speed


def build_uploaded_game_id(database_id: str, headers: chess.pgn.Headers, moves: list) -> str:
    identity = json.dumps([database_id, sorted(headers.items()), moves])
    return hashlib.sha1(identity.encode("utf-8")).hexdigest()


def build_uploaded_document(database_id: str, game: chess.pgn.Game, moves: list, position_keys: list) -> dict:
    headers = game.headers
    evaluations = read_evaluations(game)
    return {
        "_id": build_uploaded_game_id(database_id, headers, moves),
        "database_id": database_id,
        "white": read_uploaded_player(headers, "White"),
        "black": read_uploaded_player(headers, "Black"),
        "result": headers["Result"],
        "termination": read_short_header(headers, "Termination"),
        "time_control": read_short_header(headers, "TimeControl"),
        "speed": read_uploaded_speed(headers),
        "played_at": read_uploaded_date(headers),
        "eco_code": read_short_header(headers, "ECO"),
        "opening_name": read_short_header(headers, "Opening"),
        "moves": moves,
        "ply_count": len(moves),
        "position_keys": position_keys,
        "evaluations": evaluations,
        "accuracy": compute_accuracy(evaluations),
        "view_count": 0,
    }


def build_uploaded_game_record(database_id: str, game: chess.pgn.Game) -> dict | None:
    if not is_playable_game(game):
        return None
    moves, position_epds, position_keys = read_moves_and_positions(game)
    if len(moves) < MIN_PLY_COUNT:
        return None
    document = build_uploaded_document(database_id, game, moves, position_keys)
    return {"document": document, "opening_steps": build_opening_steps(moves, position_epds)}
