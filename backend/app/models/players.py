from pydantic import BaseModel


class PlayerResponse(BaseModel):
    username: str
    ratings: dict[str, int]
    games_count: int


class PlayerStatisticsResponse(BaseModel):
    username: str
    games: int
    games_by_speed: dict[str, int]
    wins: int
    draws: int
    losses: int
    average_accuracy: float | None
    games_with_accuracy: int
    average_moves: float | None


class PlayerPathStep(BaseModel):
    first_player: str
    second_player: str
    games: int


class PlayerPathResponse(BaseModel):
    players: list[str]
    steps: list[PlayerPathStep]
    message: str | None
