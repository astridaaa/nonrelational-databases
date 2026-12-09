from fastapi import BackgroundTasks, HTTPException
from redis.exceptions import RedisError

from app import trace
from app.db.neo4j_client import run_neo4j_query
from app.db.redis_client import redis_client
from app.models.common import PageSettings
from app.services import account_service
from app.services.event_service import record_event

FRIEND_LOCK_SECONDS = 10
MUTUAL_FRIEND_LIMIT = 100

LIST_FRIENDS_QUERY = """
MATCH (me:User {id: $my_id})-[friendship:FRIEND]-(friend:User)
RETURN friend.id AS user_id, friend.username AS username, friendship.since AS since
ORDER BY since DESC, username ASC
SKIP $skip LIMIT $limit
"""

COUNT_FRIENDS_QUERY = """
MATCH (me:User {id: $my_id})
RETURN COUNT { (me)-[:FRIEND]-(:User) } AS total
"""

REMOVE_FRIEND_QUERY = """
MATCH (me:User {id: $my_id})-[friendship:FRIEND]-(friend:User {id: $friend_id})
DELETE friendship
RETURN count(*) AS removed
"""

LIST_FRIEND_REQUESTS_QUERY = """
MATCH (me:User {id: $my_id})-[request:FRIEND_REQUEST]-(other:User)
RETURN other.id AS user_id, other.username AS username, startNode(request) = me AS is_outgoing
ORDER BY username
"""

CHECK_FRIEND_STATUS_QUERY = """
MATCH (me:User {id: $my_id}), (other:User {id: $other_id})
RETURN EXISTS { (me)-[:FRIEND]-(other) } AS are_friends,
       EXISTS { (me)-[:FRIEND_REQUEST]->(other) } AS has_sent_request,
       EXISTS { (other)-[:FRIEND_REQUEST]->(me) } AS has_received_request
"""

SEND_FRIEND_REQUEST_QUERY = """
MATCH (me:User {id: $my_id}), (other:User {id: $other_id})
MERGE (me)-[:FRIEND_REQUEST]->(other)
"""

ACCEPT_FRIEND_REQUEST_QUERY = """
MATCH (me:User {id: $my_id})<-[request:FRIEND_REQUEST]-(requester:User {id: $requester_id})
MERGE (me)-[friendship:FRIEND]-(requester)
ON CREATE SET friendship.since = datetime()
WITH me, requester, request
OPTIONAL MATCH (me)-[return_request:FRIEND_REQUEST]->(requester)
DELETE request, return_request
RETURN count(*) AS accepted
"""

DECLINE_FRIEND_REQUEST_QUERY = """
MATCH (me:User {id: $my_id})<-[request:FRIEND_REQUEST]-(requester:User {id: $requester_id})
DELETE request
RETURN count(*) AS declined
"""

FRIEND_SUGGESTIONS_QUERY = """
MATCH (me:User {id: $my_id})-[:FRIEND]-(friend)-[:FRIEND]-(other:User)
WHERE other <> me AND NOT (me)-[:FRIEND]-(other) AND NOT (me)-[:FRIEND_REQUEST]-(other)
RETURN other.id AS user_id, other.username AS username, count(friend) AS mutual_friends
ORDER BY mutual_friends DESC, username, user_id LIMIT 10
"""

MUTUAL_FRIENDS_QUERY = """
MATCH (me:User {id: $my_id}), (other:User {id: $other_id})
OPTIONAL MATCH (me)-[:FRIEND]-(mutual:User)-[:FRIEND]-(other)
WITH other, mutual
ORDER BY mutual.username
RETURN other.id AS other_id,
       count(mutual) AS count,
       collect(mutual {user_id: mutual.id, username: mutual.username})[0..$limit] AS items
"""

ARE_FRIENDS_QUERY = """
MATCH (author:User {id: $author_id}), (commenter:User {id: $commenter_id})
RETURN EXISTS { MATCH (author)-[:FRIEND]-(commenter) } AS is_allowed
"""

ARE_WITHIN_TWO_FRIEND_STEPS_QUERY = """
MATCH (author:User {id: $author_id}), (commenter:User {id: $commenter_id})
RETURN EXISTS { MATCH (author)-[:FRIEND*1..2]-(commenter) } AS is_allowed
"""


def is_allowed_by_query(query: str, author_id: str, commenter_id: str) -> bool:
    rows = run_neo4j_query(query, {"author_id": author_id, "commenter_id": commenter_id})
    if not rows:
        return False
    return rows[0]["is_allowed"]


def are_friends(author_id: str, commenter_id: str) -> bool:
    return is_allowed_by_query(ARE_FRIENDS_QUERY, author_id, commenter_id)


def are_within_two_friend_steps(author_id: str, commenter_id: str) -> bool:
    return is_allowed_by_query(ARE_WITHIN_TWO_FRIEND_STEPS_QUERY, author_id, commenter_id)


def build_short_user(row: dict, display_names: dict) -> dict:
    return {
        "user_id": row["user_id"],
        "username": row["username"],
        "display_name": display_names.get(row["user_id"], row["username"]),
    }


def find_display_names_for_rows(rows: list) -> dict:
    return account_service.find_display_names([row["user_id"] for row in rows])


def build_friend(row: dict, display_names: dict) -> dict:
    friend = build_short_user(row, display_names)
    friend["since"] = row["since"].to_native()
    return friend


def count_friends(user_id: str) -> int:
    rows = run_neo4j_query(COUNT_FRIENDS_QUERY, {"my_id": user_id})
    if not rows:
        return 0
    return rows[0]["total"]


def list_friends(user: dict, page_settings: PageSettings) -> dict:
    skipped_friends = (page_settings.page - 1) * page_settings.page_size
    parameters = {"my_id": user["id"], "skip": skipped_friends, "limit": page_settings.page_size}
    rows = run_neo4j_query(LIST_FRIENDS_QUERY, parameters)
    display_names = find_display_names_for_rows(rows)
    return {
        "page": page_settings.page,
        "page_size": page_settings.page_size,
        "total": count_friends(user["id"]),
        "items": [build_friend(row, display_names) for row in rows],
    }


def remove_friend(user: dict, friend_id: str) -> dict:
    rows = run_neo4j_query(REMOVE_FRIEND_QUERY, {"my_id": user["id"], "friend_id": friend_id})
    if rows[0]["removed"] == 0:
        raise HTTPException(status_code=404, detail="You are not friends with this user")
    return {"message": "Friend removed"}


def list_friend_requests(user: dict) -> dict:
    rows = run_neo4j_query(LIST_FRIEND_REQUESTS_QUERY, {"my_id": user["id"]})
    display_names = find_display_names_for_rows(rows)
    incoming = []
    outgoing = []
    for row in rows:
        if row["is_outgoing"]:
            outgoing.append(build_short_user(row, display_names))
        else:
            incoming.append(build_short_user(row, display_names))
    return {"incoming": incoming, "outgoing": outgoing}


def check_friend_request_is_allowed(status: dict) -> None:
    if status["are_friends"]:
        raise HTTPException(status_code=409, detail="You are already friends")
    if status["has_sent_request"]:
        raise HTTPException(status_code=409, detail="You already sent this user a friend request")
    if status["has_received_request"]:
        raise HTTPException(status_code=409, detail="This user already sent you a friend request, accept it instead")


def send_friend_request(user: dict, target_user_id: str, background_tasks: BackgroundTasks) -> dict:
    if target_user_id == user["id"]:
        raise HTTPException(status_code=400, detail="You cannot send a friend request to yourself")
    parameters = {"my_id": user["id"], "other_id": target_user_id}
    rows = run_neo4j_query(CHECK_FRIEND_STATUS_QUERY, parameters)
    if not rows:
        raise HTTPException(status_code=404, detail="User not found")
    check_friend_request_is_allowed(rows[0])
    run_neo4j_query(SEND_FRIEND_REQUEST_QUERY, parameters)
    background_tasks.add_task(record_event, "friend_request", user["id"], "user", target_user_id)
    return {"message": "Friend request sent"}


def build_friend_lock_key(first_user_id: str, second_user_id: str) -> str:
    smaller_id = min(first_user_id, second_user_id)
    larger_id = max(first_user_id, second_user_id)
    return f"lock:friend:{smaller_id}:{larger_id}"


def take_friend_lock(lock_key: str) -> bool:
    try:
        with trace.measure_database_call("redis"):
            is_taken = redis_client.set(lock_key, "locked", nx=True, ex=FRIEND_LOCK_SECONDS)
    except RedisError:
        raise HTTPException(status_code=503, detail="Friend requests cannot be accepted right now, please try again")
    return bool(is_taken)


def release_friend_lock(lock_key: str) -> None:
    try:
        with trace.measure_database_call("redis"):
            redis_client.delete(lock_key)
    except RedisError:
        return None


def accept_friend_request(user: dict, requester_id: str, background_tasks: BackgroundTasks) -> dict:
    lock_key = build_friend_lock_key(user["id"], requester_id)
    if not take_friend_lock(lock_key):
        raise HTTPException(status_code=409, detail="This friend request is already being accepted")
    try:
        rows = run_neo4j_query(ACCEPT_FRIEND_REQUEST_QUERY, {"my_id": user["id"], "requester_id": requester_id})
    finally:
        release_friend_lock(lock_key)
    if rows[0]["accepted"] == 0:
        raise HTTPException(status_code=404, detail="There is no friend request from this user")
    background_tasks.add_task(record_event, "friend_accept", user["id"], "user", requester_id)
    return {"message": "Friend request accepted"}


def decline_friend_request(user: dict, requester_id: str) -> dict:
    rows = run_neo4j_query(DECLINE_FRIEND_REQUEST_QUERY, {"my_id": user["id"], "requester_id": requester_id})
    if rows[0]["declined"] == 0:
        raise HTTPException(status_code=404, detail="There is no friend request from this user")
    return {"message": "Friend request declined"}


def get_friend_suggestions(user: dict) -> dict:
    rows = run_neo4j_query(FRIEND_SUGGESTIONS_QUERY, {"my_id": user["id"]})
    return {"items": rows}


def get_mutual_friends(user: dict, other_user_id: str) -> dict:
    if other_user_id == user["id"]:
        raise HTTPException(status_code=400, detail="Choose another user, not yourself")
    parameters = {"my_id": user["id"], "other_id": other_user_id, "limit": MUTUAL_FRIEND_LIMIT}
    rows = run_neo4j_query(MUTUAL_FRIENDS_QUERY, parameters)
    if not rows:
        raise HTTPException(status_code=404, detail="User not found")
    display_names = find_display_names_for_rows(rows[0]["items"])
    items = [build_short_user(item, display_names) for item in rows[0]["items"]]
    return {"user_id": other_user_id, "count": rows[0]["count"], "items": items}
