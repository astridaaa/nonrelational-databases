import chess.pgn

from app.importer.accuracy import compute_accuracy
from app.importer.game_parsing import (
    FINISHED_RESULTS,
    build_opening_steps,
    is_complete_game_text,
    parse_game,
    read_evaluations,
    read_moves_and_positions,
    read_optional_header,
    read_optional_number,
    read_played_at,
)
from app.models.common import SPEED_NAMES

LICHESS_DATABASE_ID = "lichess"
EVALUATION_MARKER = "%eval"
MIN_PLY_COUNT = 10
DEMO_PLAYER_PREFIX = "demo_player_"
INCREMENT_MOVES = 40
SPEED_LIMITS = [(29, "ultraBullet"), (179, "bullet"), (479, "blitz"), (1499, "rapid")]
SLOWEST_SPEED = "classical"
UNKNOWN_SPEED = "correspondence"


def find_speed(time_control: str) -> str:
    parts = time_control.split("+")
    if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
        return UNKNOWN_SPEED
    estimated_seconds = int(parts[0]) + INCREMENT_MOVES * int(parts[1])
    for highest_seconds, speed in SPEED_LIMITS:
        if estimated_seconds <= highest_seconds:
            return speed
    return SLOWEST_SPEED


def find_game_id(headers: chess.pgn.Headers) -> str:
    site = headers.get("Site", "")
    return site.rstrip("/").rsplit("/", 1)[-1]


def is_real_player_name(name: str | None) -> bool:
    if name is None or name in ("", "?"):
        return False
    return not name.startswith(DEMO_PLAYER_PREFIX)


def has_wanted_headers(headers: chess.pgn.Headers) -> bool:
    if headers.get("Result") not in FINISHED_RESULTS:
        return False
    if read_optional_number(headers, "WhiteElo") is None or read_optional_number(headers, "BlackElo") is None:
        return False
    if find_speed(headers.get("TimeControl", "-")) not in SPEED_NAMES:
        return False
    if not find_game_id(headers):
        return False
    return is_real_player_name(headers.get("White")) and is_real_player_name(headers.get("Black"))


def build_game_player(headers: chess.pgn.Headers, color_name: str) -> dict:
    return {
        "username": headers[color_name],
        "rating": read_optional_number(headers, f"{color_name}Elo"),
        "rating_change": read_optional_number(headers, f"{color_name}RatingDiff"),
    }


def build_game_document(headers: chess.pgn.Headers, moves: list, evaluations: list, position_keys: list) -> dict:
    return {
        "_id": find_game_id(headers),
        "database_id": LICHESS_DATABASE_ID,
        "white": build_game_player(headers, "White"),
        "black": build_game_player(headers, "Black"),
        "result": headers["Result"],
        "termination": read_optional_header(headers, "Termination"),
        "time_control": read_optional_header(headers, "TimeControl"),
        "speed": find_speed(headers["TimeControl"]),
        "played_at": read_played_at(headers),
        "eco_code": read_optional_header(headers, "ECO"),
        "opening_name": read_optional_header(headers, "Opening"),
        "moves": moves,
        "ply_count": len(moves),
        "position_keys": position_keys,
        "evaluations": evaluations,
        "accuracy": compute_accuracy(evaluations),
        "view_count": 0,
    }


def build_lichess_game_record(text: str) -> dict | None:
    if EVALUATION_MARKER not in text or not is_complete_game_text(text):
        return None
    game = parse_game(text)
    if game is None or not has_wanted_headers(game.headers):
        return None
    moves, position_epds, position_keys = read_moves_and_positions(game)
    if len(moves) < MIN_PLY_COUNT:
        return None
    document = build_game_document(game.headers, moves, read_evaluations(game), position_keys)
    return {"document": document, "opening_steps": build_opening_steps(moves, position_epds)}
