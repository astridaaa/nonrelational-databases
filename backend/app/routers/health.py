from fastapi import APIRouter

from app.models.common import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse, summary="Check that the backend is running")
def get_health():
    return {"status": "ok"}
