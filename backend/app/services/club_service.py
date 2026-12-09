import json

from bson import ObjectId
from fastapi import BackgroundTasks, HTTPException
from neo4j.exceptions import DriverError, Neo4jError
from pymongo import DESCENDING
from redis.exceptions import RedisError

from app import trace
from app.db.mongo_client import database, get_time_as_stored_in_mongo
from app.db.neo4j_client import run_neo4j_query
from app.db.redis_client import redis_client
from app.models.clubs import CreateClubRequest
from app.models.common import PageSettings
from app.page_settings import build_page, count_skipped_items
from app.services.event_service import record_event
from app.services.search_index_service import index_club, remove_club_from_search

CLUB_LEADERBOARD_CACHE_SECONDS = 300
LEADERBOARD_SPEEDS = ["bullet", "blitz", "rapid", "classical"]
NEWEST_CLUBS_FIRST = [("created_at", DESCENDING), ("_id", DESCENDING)]
CLUB_SUMMARY_FIELDS = ["name", "description", "visibility"]

CREATE_CLUB_NODE_QUERY = """
MATCH (owner:User {id: $owner_id})
CREATE (club:Club {id: $club_id, name: $name, visibility: $visibility})
CREATE (owner)-[membership:MEMBER_OF {role: 'owner', since: datetime()}]->(club)
RETURN membership.since AS since
"""

FIND_MEMBERSHIP_QUERY = """
MATCH (member:User {id: $user_id})-[membership:MEMBER_OF]->(club:Club {id: $club_id})
RETURN member.id AS user_id, member.username AS username, membership.role AS role, membership.since AS since
"""

COUNT_MEMBERS_QUERY = """
UNWIND $club_ids AS club_id
MATCH (club:Club {id: club_id})
RETURN club.id AS club_id, COUNT { (:User)-[:MEMBER_OF]->(club) } AS member_count
"""

MY_CLUBS_QUERY = """
MATCH (me:User {id: $my_id})-[membership:MEMBER_OF]->(club:Club)
RETURN club.id AS id, club.name AS name, club.visibility AS visibility,
       COUNT { (:User)-[:MEMBER_OF]->(club) } AS member_count
ORDER BY membership.since DESC, club.id DESC
SKIP $skip LIMIT $limit
"""

COUNT_MY_CLUBS_QUERY = """
MATCH (me:User {id: $my_id})
RETURN COUNT { (me)-[:MEMBER_OF]->(:Club) } AS total
"""

MY_INVITATIONS_QUERY = """
MATCH (me:User {id: $my_id})-[:INVITED]->(club:Club)
RETURN club.id AS id, club.name AS name, club.visibility AS visibility,
       COUNT { (:User)-[:MEMBER_OF]->(club) } AS member_count
ORDER BY club.name, club.id
SKIP $skip LIMIT $limit
"""

COUNT_MY_INVITATIONS_QUERY = """
MATCH (me:User {id: $my_id})
RETURN COUNT { (me)-[:INVITED]->(:Club) } AS total
"""

CLUB_MEMBERS_QUERY = """
MATCH (club:Club {id: $club_id})<-[membership:MEMBER_OF]-(member:User)
RETURN member.id AS user_id, member.username AS username, membership.role AS role, membership.since AS since
ORDER BY CASE membership.role WHEN 'owner' THEN 0 WHEN 'moderator' THEN 1 ELSE 2 END, membership.since
"""

DELETE_CLUB_NODE_QUERY = """
MATCH (club:Club {id: $club_id})
DETACH DELETE club
"""

CLUB_PLAYERS_QUERY = """
MATCH (club:Club {id: $club_id})<-[:MEMBER_OF]-(member:User)-[:PLAYS_AS]->(player:Player)
RETURN member.id AS user_id, member.username AS username, player.username AS player_username
"""


def build_member(row: dict) -> dict:
    return {"user_id": row["user_id"], "username": row["username"], "role": row["role"], "since": row["since"].to_native()}


def find_club_document(club_id: str) -> dict:
    if not ObjectId.is_valid(club_id):
        raise HTTPException(status_code=404, detail="Club not found")
    with trace.measure_database_call("mongo"):
        club = database.clubs.find_one({"_id": ObjectId(club_id)})
    if club is None:
        raise HTTPException(status_code=404, detail="Club not found")
    return club


def find_membership(club_id: str, user_id: str) -> dict | None:
    rows = run_neo4j_query(FIND_MEMBERSHIP_QUERY, {"club_id": club_id, "user_id": user_id})
    if not rows:
        return None
    return build_member(rows[0])


def find_visible_club(club_id: str, user: dict) -> dict:
    club = find_club_document(club_id)
    membership = find_membership(club_id, user["id"])
    if club["visibility"] == "private" and membership is None:
        raise HTTPException(status_code=404, detail="Club not found")
    club["my_role"] = None
    if membership is not None:
        club["my_role"] = membership["role"]
    return club


def check_is_owner(club: dict) -> None:
    if club["my_role"] != "owner":
        raise HTTPException(status_code=403, detail="Only the club owner can do this")


def check_can_manage(club: dict) -> None:
    if club["my_role"] not in ("owner", "moderator"):
        raise HTTPException(status_code=403, detail="Only the club owner and moderators can do this")


def find_member_counts(club_ids: list) -> dict:
    rows = run_neo4j_query(COUNT_MEMBERS_QUERY, {"club_ids": club_ids})
    member_counts = {}
    for row in rows:
        member_counts[row["club_id"]] = row["member_count"]
    return member_counts


def build_club_summary(document: dict, member_counts: dict) -> dict:
    club_id = str(document["_id"])
    return {
        "id": club_id,
        "name": document["name"],
        "description": document["description"],
        "visibility": document["visibility"],
        "member_count": member_counts.get(club_id, 0),
    }


def list_public_clubs(page_settings: PageSettings) -> dict:
    public_filter = {"visibility": "public"}
    with trace.measure_database_call("mongo"):
        cursor = database.clubs.find(public_filter, CLUB_SUMMARY_FIELDS).sort(NEWEST_CLUBS_FIRST)
        documents = list(cursor.skip(count_skipped_items(page_settings)).limit(page_settings.page_size))
        total = database.clubs.count_documents(public_filter)
    member_counts = find_member_counts([str(document["_id"]) for document in documents])
    items = [build_club_summary(document, member_counts) for document in documents]
    return build_page(items, total, page_settings)


def find_club_descriptions(club_ids: list) -> dict:
    object_ids = [ObjectId(club_id) for club_id in club_ids if ObjectId.is_valid(club_id)]
    if not object_ids:
        return {}
    with trace.measure_database_call("mongo"):
        documents = database.clubs.find({"_id": {"$in": object_ids}}, {"description": True})
        descriptions = {}
        for document in documents:
            descriptions[str(document["_id"])] = document["description"]
    return descriptions


def list_clubs_from_graph(user: dict, page_settings: PageSettings, list_query: str, count_query: str) -> dict:
    parameters = {"my_id": user["id"], "skip": count_skipped_items(page_settings), "limit": page_settings.page_size}
    rows = run_neo4j_query(list_query, parameters)
    total = run_neo4j_query(count_query, {"my_id": user["id"]})[0]["total"]
    descriptions = find_club_descriptions([row["id"] for row in rows])
    for row in rows:
        row["description"] = descriptions.get(row["id"], "")
    return build_page(rows, total, page_settings)


def list_my_clubs(user: dict, page_settings: PageSettings) -> dict:
    return list_clubs_from_graph(user, page_settings, MY_CLUBS_QUERY, COUNT_MY_CLUBS_QUERY)


def list_my_invitations(user: dict, page_settings: PageSettings) -> dict:
    return list_clubs_from_graph(user, page_settings, MY_INVITATIONS_QUERY, COUNT_MY_INVITATIONS_QUERY)


def build_club_detail(club: dict, members: list) -> dict:
    return {
        "id": str(club["_id"]),
        "name": club["name"],
        "description": club["description"],
        "visibility": club["visibility"],
        "owner_id": club["owner_id"],
        "created_at": club["created_at"],
        "members": members,
    }


def create_club_in_graph(club: dict, owner: dict) -> list:
    parameters = {"owner_id": owner["id"], "club_id": str(club["_id"]), "name": club["name"], "visibility": club["visibility"]}
    try:
        rows = run_neo4j_query(CREATE_CLUB_NODE_QUERY, parameters)
    except (DriverError, Neo4jError, ValueError):
        rows = []
    if not rows:
        with trace.measure_database_call("mongo"):
            database.clubs.delete_one({"_id": club["_id"]})
        raise HTTPException(status_code=503, detail="Could not create the club, please try again")
    return rows


def create_club(owner: dict, request: CreateClubRequest, background_tasks: BackgroundTasks) -> dict:
    club = {
        "name": request.name,
        "description": request.description,
        "visibility": request.visibility,
        "owner_id": owner["id"],
        "created_at": get_time_as_stored_in_mongo(),
    }
    with trace.measure_database_call("mongo"):
        database.clubs.insert_one(club)
    rows = create_club_in_graph(club, owner)
    owner_member = {"user_id": owner["id"], "username": owner["username"], "role": "owner", "since": rows[0]["since"]}
    club_id = str(club["_id"])
    background_tasks.add_task(record_event, "club_create", owner["id"], "club", club_id)
    club_for_search = {"id": club_id, "name": club["name"], "description": club["description"], "visibility": club["visibility"]}
    background_tasks.add_task(index_club, club_for_search)
    return build_club_detail(club, [build_member(owner_member)])


def get_club(club_id: str, user: dict) -> dict:
    club = find_visible_club(club_id, user)
    rows = run_neo4j_query(CLUB_MEMBERS_QUERY, {"club_id": club_id})
    return build_club_detail(club, [build_member(row) for row in rows])


def build_leaderboard_cache_key(club_id: str, speed: str) -> str:
    return f"cache:club_leaderboard:{club_id}:{speed}"


def delete_leaderboard_cache(club_id: str) -> None:
    cache_keys = [build_leaderboard_cache_key(club_id, speed) for speed in LEADERBOARD_SPEEDS]
    try:
        with trace.measure_database_call("redis"):
            redis_client.delete(*cache_keys)
    except RedisError:
        return None


def delete_club(club_id: str, user: dict, background_tasks: BackgroundTasks) -> dict:
    club = find_visible_club(club_id, user)
    check_is_owner(club)
    with trace.measure_database_call("mongo"):
        database.clubs.delete_one({"_id": club["_id"]})
    run_neo4j_query(DELETE_CLUB_NODE_QUERY, {"club_id": club_id})
    delete_leaderboard_cache(club_id)
    background_tasks.add_task(remove_club_from_search, club_id)
    return {"message": "Club deleted"}


def read_cached_leaderboard(cache_key: str) -> dict | None:
    with trace.measure_database_call("redis"):
        cached_text = redis_client.get(cache_key)
    if cached_text is None:
        return None
    return json.loads(cached_text)


def save_leaderboard_to_cache(cache_key: str, leaderboard: dict) -> None:
    try:
        with trace.measure_database_call("redis"):
            redis_client.set(cache_key, json.dumps(leaderboard), ex=CLUB_LEADERBOARD_CACHE_SECONDS)
    except RedisError:
        return None


def find_player_ratings(player_usernames: list, speed: str) -> dict:
    if not player_usernames:
        return {}
    rating_field = f"ratings.{speed}"
    with trace.measure_database_call("mongo"):
        documents = database.players.find({"_id": {"$in": player_usernames}}, {rating_field: True})
        ratings = {}
        for document in documents:
            rating = document.get("ratings", {}).get(speed)
            if rating is not None:
                ratings[document["_id"]] = rating
    return ratings


def build_club_leaderboard(club_id: str, speed: str) -> dict:
    rows = run_neo4j_query(CLUB_PLAYERS_QUERY, {"club_id": club_id})
    ratings = find_player_ratings([row["player_username"] for row in rows], speed)
    entries = []
    for row in rows:
        if row["player_username"] in ratings:
            entry = dict(row)
            entry["rating"] = ratings[row["player_username"]]
            entries.append(entry)
    entries.sort(key=lambda entry: (-entry["rating"], entry["username"]))
    for position, entry in enumerate(entries):
        entry["rank"] = position + 1
    return {"club_id": club_id, "speed": speed, "items": entries}


def get_club_leaderboard(club_id: str, speed: str, user: dict) -> dict:
    find_visible_club(club_id, user)
    cache_key = build_leaderboard_cache_key(club_id, speed)
    try:
        cached_leaderboard = read_cached_leaderboard(cache_key)
    except RedisError:
        return build_club_leaderboard(club_id, speed)
    trace.record_cache_result(cached_leaderboard is not None)
    if cached_leaderboard is not None:
        return cached_leaderboard
    leaderboard = build_club_leaderboard(club_id, speed)
    save_leaderboard_to_cache(cache_key, leaderboard)
    return leaderboard
