from typing import Literal

from pydantic import BaseModel

DatabaseStatus = Literal["ok", "down"]


class HealthResponse(BaseModel):
    status: DatabaseStatus
    mongo: DatabaseStatus
    redis: DatabaseStatus
    neo4j: DatabaseStatus
    elasticsearch: DatabaseStatus
