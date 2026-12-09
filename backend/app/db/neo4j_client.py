from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable

from app import settings, trace

NEO4J_TIMEOUT_SECONDS = 2
NEO4J_RETRY_SECONDS = 2

UNIQUE_CONSTRAINT_QUERIES = [
    "CREATE CONSTRAINT user_id_is_unique IF NOT EXISTS FOR (user:User) REQUIRE user.id IS UNIQUE",
    "CREATE CONSTRAINT player_username_is_unique IF NOT EXISTS FOR (player:Player) REQUIRE player.username IS UNIQUE",
    "CREATE CONSTRAINT club_id_is_unique IF NOT EXISTS FOR (club:Club) REQUIRE club.id IS UNIQUE",
    "CREATE CONSTRAINT position_key_is_unique IF NOT EXISTS FOR (position:Position) REQUIRE position.key IS UNIQUE",
]

neo4j_driver = GraphDatabase.driver(
    settings.NEO4J_URL,
    auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
    connection_timeout=NEO4J_TIMEOUT_SECONDS,
    connection_acquisition_timeout=NEO4J_TIMEOUT_SECONDS,
    max_transaction_retry_time=NEO4J_RETRY_SECONDS,
)


def create_neo4j_constraints() -> None:
    for query in UNIQUE_CONSTRAINT_QUERIES:
        neo4j_driver.execute_query(query)


def run_neo4j_query(query: str, parameters: dict) -> list[dict]:
    with trace.measure_database_call("neo4j"):
        try:
            result = neo4j_driver.execute_query(query, parameters)
        except ValueError as error:
            raise ServiceUnavailable(f"Neo4j cannot be reached: {error}")
    return [record.data() for record in result.records]
