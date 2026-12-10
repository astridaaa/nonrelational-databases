import io
from collections.abc import Iterator
from datetime import datetime, timezone

import chess
import chess.engine
import chess.pgn
import chess.polyglot

SIGNED_64_BIT_LIMIT = 2 ** 63
UNSIGNED_64_BIT_RANGE = 2 ** 64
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


def compute_position_key(board: chess.Board) -> int:
    if board.ep_square is not None and not board.has_legal_en_passant():
        board = board.copy(stack=False)
        board.ep_square = None
    key = chess.polyglot.zobrist_hash(board)
    if key >= SIGNED_64_BIT_LIMIT:
        return key - UNSIGNED_64_BIT_RANGE
    return key


def build_position_keys_from_moves(moves: list) -> list:
    board = chess.Board()
    position_keys = [compute_position_key(board)]
    for san in moves:
        board.push_san(san)
        position_keys.append(compute_position_key(board))
    return position_keys


def read_moves_and_positions(game: chess.pgn.Game) -> tuple[list, list, list]:
    board = game.board()
    moves = []
    position_epds = [board.epd()]
    position_keys = [compute_position_key(board)]
    for move in game.mainline_moves():
        moves.append(board.san(move))
        board.push(move)
        position_epds.append(board.epd())
        position_keys.append(compute_position_key(board))
    return moves, position_epds, position_keys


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


def build_opening_steps(moves: list, position_epds: list) -> list:
    steps = []
    for ply in range(len(moves)):
        steps.append((position_epds[ply], moves[ply], position_epds[ply + 1]))
    return steps


def is_complete_game_text(text: str) -> bool:
    return text.rstrip().endswith(FINISHED_RESULTS)
