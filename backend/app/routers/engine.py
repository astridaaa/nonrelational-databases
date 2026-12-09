from fastapi import APIRouter

from app.models.engine import EvaluationResponse
from app.services import engine_service

router = APIRouter(tags=["Engine"])


@router.get(
    "/engine/evaluation",
    response_model=EvaluationResponse,
    summary="Stockfish evaluation of a position",
    description=(
        "Always from White's side. `centipawns` 120 means White is better by 1.2 pawns. "
        "For a forced mate `centipawns` is null and `mate_in` is positive when White mates, negative when Black mates. "
        "Checkmate on the board gives `mate_in` 0, a drawn position gives `centipawns` 0. "
        "Results are cached in Redis for 7 days under the position key, so `X-Cache` shows MISS and then HIT. "
        "If Redis is down the engine still answers, without the cache. "
        "An invalid or illegal `fen` returns 400, and 503 means the engine could not run."
    ),
)
def get_evaluation(fen: str):
    return engine_service.get_position_evaluation(fen)
