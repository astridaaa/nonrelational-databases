from fastapi import APIRouter, Response

from app.models.health import HealthResponse
from app.services import health_service

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Check that the backend and its databases are running",
    description="Pings MongoDB, Redis, Neo4j and Elasticsearch. Answers 200 when all are reachable, and 503 when any of them is down.",
    responses={503: {"model": HealthResponse, "description": "At least one database is down"}},
)
def get_health(response: Response):
    result = health_service.check_databases()
    if result["status"] != "ok":
        response.status_code = 503
    return result
