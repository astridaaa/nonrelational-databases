from pydantic import BaseModel


class ResultCounts(BaseModel):
    white_wins: int
    draws: int
    black_wins: int


class ExplorerMove(ResultCounts):
    san: str
    games: int
    next_fen: str


class ExplorerResponse(ResultCounts):
    total_games: int
    moves: list[ExplorerMove]
