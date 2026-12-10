from app import trace
from app.db.mongo_client import database
from app.db.neo4j_client import neo4j_driver
from app.importer.game_saver import delete_explorer_cache, import_search_client
from app.importer.lichess_games import DEMO_PLAYER_PREFIX, LICHESS_DATABASE_ID

DELETE_MOVES_QUERY = """
MATCH ()-[move:MOVE]->()
WHERE move.database_id = $database_id
CALL (move) {
    DELETE move
} IN TRANSACTIONS OF 10000 ROWS
"""

DELETE_PLAYER_PAIRS_QUERY = """
MATCH ()-[pair:PLAYED_AGAINST]->()
CALL (pair) {
    DELETE pair
} IN TRANSACTIONS OF 10000 ROWS
"""

DELETE_LONELY_POSITIONS_QUERY = """
MATCH (position:Position)
WHERE NOT (position)--()
CALL (position) {
    DELETE position
} IN TRANSACTIONS OF 10000 ROWS
"""

DELETE_LONELY_PLAYERS_QUERY = """
MATCH (player:Player)
WHERE NOT (player)--() AND NOT player.username STARTS WITH $demo_prefix
CALL (player) {
    DELETE player
} IN TRANSACTIONS OF 10000 ROWS
"""

NOT_DEMO_PLAYER = {"$not": {"$regex": "^" + DEMO_PLAYER_PREFIX}}


def run_in_small_transactions(query: str, parameters: dict) -> int:
    with trace.measure_database_call("neo4j"):
        with neo4j_driver.session() as session:
            summary = session.run(query, parameters).consume()
    return summary.counters.relationships_deleted + summary.counters.nodes_deleted


def delete_lichess_graph() -> dict:
    return {
        "neo4j_moves": run_in_small_transactions(DELETE_MOVES_QUERY, {"database_id": LICHESS_DATABASE_ID}),
        "neo4j_played_against": run_in_small_transactions(DELETE_PLAYER_PAIRS_QUERY, {}),
        "neo4j_positions": run_in_small_transactions(DELETE_LONELY_POSITIONS_QUERY, {}),
        "neo4j_players": run_in_small_transactions(DELETE_LONELY_PLAYERS_QUERY, {"demo_prefix": DEMO_PLAYER_PREFIX}),
    }


def delete_from_search(index_name: str, query: dict) -> int:
    response = import_search_client.delete_by_query(index=index_name, query=query, refresh=True, conflicts="proceed")
    return response["deleted"]


def delete_lichess_search_documents() -> dict:
    lichess_games = {"term": {"database_id": LICHESS_DATABASE_ID}}
    not_demo_players = {"bool": {"must_not": {"prefix": {"username.keyword": DEMO_PLAYER_PREFIX}}}}
    return {
        "search_games": delete_from_search("games", lichess_games),
        "search_player_games": delete_from_search("player_games", lichess_games),
        "search_players": delete_from_search("players", not_demo_players),
    }


def delete_lichess_documents() -> dict:
    deleted_games = database.games.delete_many({"database_id": LICHESS_DATABASE_ID}).deleted_count
    deleted_players = database.players.delete_many({"_id": NOT_DEMO_PLAYER}).deleted_count
    database.game_databases.update_one({"_id": LICHESS_DATABASE_ID}, {"$set": {"games_count": 0}})
    return {"mongo_games": deleted_games, "mongo_players": deleted_players}


def reset_lichess_data() -> dict:
    counts = delete_lichess_documents()
    counts.update(delete_lichess_search_documents())
    counts.update(delete_lichess_graph())
    counts["redis_explorer_cache"] = delete_explorer_cache(LICHESS_DATABASE_ID)
    return counts
