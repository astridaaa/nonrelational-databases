import chess
from fastapi import HTTPException

SAMPLE_CENTIPAWNS = 30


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


def get_position_evaluation(fen: str) -> dict:
    board = read_board_from_fen(fen)
    if board.is_checkmate():
        return {"centipawns": None, "mate_in": 0}
    if board.is_game_over():
        return {"centipawns": 0, "mate_in": None}
    return {"centipawns": SAMPLE_CENTIPAWNS, "mate_in": None}
