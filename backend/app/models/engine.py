from pydantic import BaseModel


class EvaluationResponse(BaseModel):
    centipawns: int | None
    mate_in: int | None
