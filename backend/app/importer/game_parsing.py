import io
from collections.abc import Iterator
from datetime import datetime, timezone

import chess
import chess.engine
import chess.pgn

OPENING_TREE_PLIES = 40
MATE_CENTIPAWNS = 1000
FINISHED_RESULTS = ("1-0", "0-1", "1/2-1/2")
UNKNOWN_HEADER_VALUES = ("", "?")
PGN_TIME_FORMAT = "%Y.%m.%d %H:%M:%S"


def parse_game(text: str) -> chess.pgn.Game | None:
    game = chess.pgn.read_game(io.StringIO(text))
    if game is None or game.errors:
        return None
    return game


def read_games(text: str) -> Iterator[chess.pgn.Game]:
    stream = io.StringIO(text)
    game = chess.pgn.read_game(stream)
    while game is not None:
        yield game
        game = chess.pgn.read_game(stream)


def read_optional_header(headers: chess.pgn.Headers, name: str) -> str | None:
    value = headers.get(name, "?")
    if value in UNKNOWN_HEADER_VALUES:
        return None
    return value


def read_optional_number(headers: chess.pgn.Headers, name: str) -> int | None:
    value = headers.get(name, "?")
    try:
        return int(value)
    except ValueError:
        return None


def read_played_at(headers: chess.pgn.Headers) -> datetime | None:
    text = f"{headers.get('UTCDate', '?')} {headers.get('UTCTime', '?')}"
    try:
        played_at = datetime.strptime(text, PGN_TIME_FORMAT)
    except ValueError:
        return None
    return played_at.replace(tzinfo=timezone.utc)


def read_moves_and_position_keys(game: chess.pgn.Game) -> tuple[list, list]:
    board = game.board()
    moves = []
    position_keys = [board.epd()]
    for move in game.mainline_moves():
        moves.append(board.san(move))
        board.push(move)
        if len(position_keys) <= OPENING_TREE_PLIES:
            position_keys.append(board.epd())
    return moves, position_keys


def convert_to_centipawns(score: chess.engine.Score) -> int:
    if not score.is_mate():
        return score.score()
    if score > chess.engine.Cp(0):
        return MATE_CENTIPAWNS
    return -MATE_CENTIPAWNS


def read_evaluations(game: chess.pgn.Game) -> list[int]:
    evaluations = []
    for node in game.mainline():
        score = node.eval()
        if score is None:
            break
        evaluations.append(convert_to_centipawns(score.white()))
    return evaluations


def build_opening_steps(moves: list, position_keys: list) -> list:
    steps = []
    for ply in range(len(position_keys) - 1):
        steps.append((position_keys[ply], moves[ply], position_keys[ply + 1]))
    return steps


def is_complete_game_text(text: str) -> bool:
    return text.rstrip().endswith(FINISHED_RESULTS)
