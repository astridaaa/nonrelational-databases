from fastapi import BackgroundTasks, HTTPException
from redis.exceptions import RedisError

from app import trace
from app.db.neo4j_client import run_neo4j_query
from app.db.redis_client import redis_client
from app.models.clubs import UpdateMemberRoleRequest
from app.services.club_service import check_can_manage, check_is_owner, find_club_document, find_membership, find_visible_club
from app.services.event_service import record_event

CLUB_REQUEST_LOCK_SECONDS = 10

LIST_JOIN_REQUESTS_QUERY = """
MATCH (club:Club {id: $club_id})<-[:JOIN_REQUEST]-(requester:User)
RETURN requester.id AS user_id, requester.username AS username
ORDER BY username
"""

CREATE_JOIN_REQUEST_QUERY = """
MATCH (requester:User {id: $user_id}), (club:Club {id: $club_id})
SET requester.is_being_changed = true
REMOVE requester.is_being_changed
WITH requester, club,
     EXISTS { (requester)-[:MEMBER_OF]->(club) } AS is_member,
     EXISTS { (requester)-[:JOIN_REQUEST]->(club) } AS has_requested,
     EXISTS { (requester)-[:INVITED]->(club) } AS is_invited
CALL (requester, club, is_member, has_requested, is_invited) {
    WITH requester, club WHERE NOT is_member AND NOT has_requested AND NOT is_invited
    CREATE (requester)-[:JOIN_REQUEST]->(club)
}
RETURN is_member, has_requested, is_invited
"""

APPROVE_JOIN_REQUEST_QUERY = """
MATCH (requester:User {id: $user_id})-[request:JOIN_REQUEST]->(club:Club {id: $club_id})
MERGE (requester)-[membership:MEMBER_OF]->(club)
ON CREATE SET membership.role = 'member', membership.since = datetime()
WITH requester, club, request
OPTIONAL MATCH (requester)-[invitation:INVITED]->(club)
DELETE request, invitation
RETURN count(*) AS approved
"""

REJECT_JOIN_REQUEST_QUERY = """
MATCH (requester:User {id: $user_id})-[request:JOIN_REQUEST]->(club:Club {id: $club_id})
DELETE request
RETURN count(*) AS rejected
"""

INVITE_USER_QUERY = """
MATCH (invited:User {id: $user_id}), (club:Club {id: $club_id})
SET invited.is_being_changed = true
REMOVE invited.is_being_changed
WITH invited, club,
     EXISTS { (invited)-[:MEMBER_OF]->(club) } AS is_member,
     EXISTS { (invited)-[:INVITED]->(club) } AS is_invited
CALL (invited, club, is_member, is_invited) {
    WITH invited, club WHERE NOT is_member AND NOT is_invited
    CREATE (invited)-[:INVITED]->(club)
}
RETURN is_member, is_invited
"""

ACCEPT_INVITATION_QUERY = """
MATCH (invited:User {id: $user_id})-[invitation:INVITED]->(club:Club {id: $club_id})
MERGE (invited)-[membership:MEMBER_OF]->(club)
ON CREATE SET membership.role = 'member', membership.since = datetime()
WITH invited, club, invitation
OPTIONAL MATCH (invited)-[request:JOIN_REQUEST]->(club)
DELETE invitation, request
RETURN count(*) AS accepted
"""

CHANGE_ROLE_QUERY = """
MATCH (member:User {id: $user_id})-[membership:MEMBER_OF]->(club:Club {id: $club_id})
SET membership.role = $role
RETURN member.id AS user_id, member.username AS username, membership.role AS role, membership.since AS since
"""

REMOVE_MEMBER_QUERY = """
MATCH (member:User {id: $user_id})-[membership:MEMBER_OF]->(club:Club {id: $club_id})
DELETE membership
RETURN count(*) AS removed
"""


def build_club_request_lock_key(club_id: str, user_id: str) -> str:
    return f"lock:club_request:{club_id}:{user_id}"


def take_club_request_lock(lock_key: str) -> bool:
    try:
        with trace.measure_database_call("redis"):
            is_taken = redis_client.set(lock_key, "locked", nx=True, ex=CLUB_REQUEST_LOCK_SECONDS)
    except RedisError:
        raise HTTPException(status_code=503, detail="Club requests cannot be handled right now, please try again")
    return bool(is_taken)


def release_club_request_lock(lock_key: str) -> None:
    try:
        with trace.measure_database_call("redis"):
            redis_client.delete(lock_key)
    except RedisError:
        return None


def run_query_with_club_request_lock(query: str, club_id: str, user_id: str) -> list:
    lock_key = build_club_request_lock_key(club_id, user_id)
    if not take_club_request_lock(lock_key):
        raise HTTPException(status_code=409, detail="This request is already being handled")
    try:
        return run_neo4j_query(query, {"club_id": club_id, "user_id": user_id})
    finally:
        release_club_request_lock(lock_key)


def list_join_requests(club_id: str, user: dict) -> dict:
    club = find_visible_club(club_id, user)
    check_can_manage(club)
    return {"items": run_neo4j_query(LIST_JOIN_REQUESTS_QUERY, {"club_id": club_id})}


def check_join_request_was_created(status: dict) -> None:
    if status["is_member"]:
        raise HTTPException(status_code=409, detail="You are already a member of this club")
    if status["has_requested"]:
        raise HTTPException(status_code=409, detail="You already asked to join this club")
    if status["is_invited"]:
        raise HTTPException(status_code=409, detail="This club already invited you, accept the invitation instead")


def create_join_request(club_id: str, user: dict) -> dict:
    club = find_visible_club(club_id, user)
    if club["my_role"] is not None:
        raise HTTPException(status_code=409, detail="You are already a member of this club")
    rows = run_neo4j_query(CREATE_JOIN_REQUEST_QUERY, {"club_id": club_id, "user_id": user["id"]})
    if not rows:
        raise HTTPException(status_code=404, detail="Club not found")
    check_join_request_was_created(rows[0])
    return {"message": "Join request sent"}


def approve_join_request(club_id: str, requester_id: str, approver: dict, background_tasks: BackgroundTasks) -> dict:
    check_can_manage(find_visible_club(club_id, approver))
    rows = run_query_with_club_request_lock(APPROVE_JOIN_REQUEST_QUERY, club_id, requester_id)
    if rows[0]["approved"] == 0:
        raise HTTPException(status_code=404, detail="There is no join request from this user")
    background_tasks.add_task(record_event, "club_join", requester_id, "club", club_id)
    return {"message": "Join request approved"}


def reject_join_request(club_id: str, requester_id: str, rejecter: dict) -> dict:
    check_can_manage(find_visible_club(club_id, rejecter))
    rows = run_neo4j_query(REJECT_JOIN_REQUEST_QUERY, {"club_id": club_id, "user_id": requester_id})
    if rows[0]["rejected"] == 0:
        raise HTTPException(status_code=404, detail="There is no join request from this user")
    return {"message": "Join request rejected"}


def invite_user(club_id: str, invited_user_id: str, inviter: dict) -> dict:
    check_can_manage(find_visible_club(club_id, inviter))
    rows = run_neo4j_query(INVITE_USER_QUERY, {"club_id": club_id, "user_id": invited_user_id})
    if not rows:
        raise HTTPException(status_code=404, detail="User not found")
    if rows[0]["is_member"]:
        raise HTTPException(status_code=409, detail="This user is already a member of this club")
    if rows[0]["is_invited"]:
        raise HTTPException(status_code=409, detail="This user is already invited")
    return {"message": "Invitation sent"}


def accept_invitation(club_id: str, user: dict, background_tasks: BackgroundTasks) -> dict:
    find_club_document(club_id)
    rows = run_query_with_club_request_lock(ACCEPT_INVITATION_QUERY, club_id, user["id"])
    if rows[0]["accepted"] == 0:
        raise HTTPException(status_code=404, detail="You have no invitation to this club")
    background_tasks.add_task(record_event, "club_join", user["id"], "club", club_id)
    return {"message": "Invitation accepted"}


def find_member_or_404(club_id: str, user_id: str) -> dict:
    member = find_membership(club_id, user_id)
    if member is None:
        raise HTTPException(status_code=404, detail="This user is not a member of this club")
    return member


def change_member_role(club_id: str, member_id: str, request: UpdateMemberRoleRequest, changer: dict) -> dict:
    check_is_owner(find_visible_club(club_id, changer))
    if member_id == changer["id"]:
        raise HTTPException(status_code=403, detail="You cannot change your own role")
    member = find_member_or_404(club_id, member_id)
    if member["role"] == "owner":
        raise HTTPException(status_code=403, detail="The owner's role cannot be changed")
    rows = run_neo4j_query(CHANGE_ROLE_QUERY, {"club_id": club_id, "user_id": member_id, "role": request.role})
    if not rows:
        raise HTTPException(status_code=404, detail="This user is not a member of this club")
    member = rows[0]
    member["since"] = member["since"].to_native()
    return member


def is_allowed_to_remove(remover_role: str | None, target_role: str) -> bool:
    if remover_role == "owner":
        return True
    if remover_role == "moderator":
        return target_role == "member"
    return False


def remove_member(club_id: str, member_id: str, remover: dict) -> dict:
    club = find_visible_club(club_id, remover)
    member = find_member_or_404(club_id, member_id)
    is_leaving = member_id == remover["id"]
    if is_leaving and member["role"] == "owner":
        raise HTTPException(status_code=403, detail="The owner cannot leave the club, delete the club instead")
    if not is_leaving and not is_allowed_to_remove(club["my_role"], member["role"]):
        raise HTTPException(status_code=403, detail="You are not allowed to remove this member")
    rows = run_neo4j_query(REMOVE_MEMBER_QUERY, {"club_id": club_id, "user_id": member_id})
    if rows[0]["removed"] == 0:
        raise HTTPException(status_code=404, detail="This user is not a member of this club")
    if is_leaving:
        return {"message": "You left the club"}
    return {"message": "Member removed"}
