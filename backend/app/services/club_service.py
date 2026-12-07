from datetime import datetime, timezone

from fastapi import HTTPException

from app.models.clubs import CreateClubRequest, UpdateMemberRoleRequest
from app.models.common import PageSettings
from app.services import sample_data


def is_club_member(club: dict, user_id: str) -> bool:
    for member in club["members"]:
        if member["user_id"] == user_id:
            return True
    return False


def can_see_club(club: dict, user_id: str) -> bool:
    if club["visibility"] == "public":
        return True
    return is_club_member(club, user_id)


def get_visible_club(club_id: str, user: dict) -> dict:
    club = sample_data.find_sample_club(club_id)
    if club is None:
        raise HTTPException(status_code=404, detail="Club not found")
    if not can_see_club(club, user["id"]):
        raise HTTPException(status_code=404, detail="Club not found")
    return club


def build_club_summary(club: dict) -> dict:
    return {
        "id": club["id"],
        "name": club["name"],
        "description": club["description"],
        "visibility": club["visibility"],
        "member_count": len(club["members"]),
    }


def list_public_clubs(page_settings: PageSettings) -> dict:
    summaries = []
    for club in sample_data.build_sample_clubs():
        if club["visibility"] == "public":
            summaries.append(build_club_summary(club))
    return sample_data.build_page(summaries, page_settings)


def list_my_clubs(user: dict, page_settings: PageSettings) -> dict:
    summaries = []
    for club in sample_data.build_sample_clubs():
        if is_club_member(club, user["id"]):
            summaries.append(build_club_summary(club))
    return sample_data.build_page(summaries, page_settings)


def list_my_invitations(user: dict, page_settings: PageSettings) -> dict:
    inviting_club = sample_data.find_sample_club(sample_data.SAMPLE_OTHER_PRIVATE_CLUB_ID)
    summaries = [build_club_summary(inviting_club)]
    return sample_data.build_page(summaries, page_settings)


def create_club(owner: dict, request: CreateClubRequest) -> dict:
    now = datetime.now(timezone.utc)
    owner_member = {"user_id": owner["id"], "username": owner["username"], "role": "owner", "since": now}
    return {
        "id": sample_data.SAMPLE_PUBLIC_CLUB_ID,
        "name": request.name,
        "description": request.description,
        "visibility": request.visibility,
        "owner_id": owner["id"],
        "created_at": now,
        "members": [owner_member],
    }


def get_club(club_id: str, user: dict) -> dict:
    return get_visible_club(club_id, user)


def delete_club(club_id: str, user: dict) -> dict:
    return {"message": "Club deleted"}


def list_join_requests(club_id: str, user: dict) -> dict:
    requester = {"user_id": sample_data.SAMPLE_OTHER_USER_ID, "username": "jonas"}
    return {"items": [requester]}


def create_join_request(club_id: str, user: dict) -> dict:
    return {"message": "Join request sent"}


def approve_join_request(club_id: str, requester_id: str, approver: dict) -> dict:
    return {"message": "Join request approved"}


def reject_join_request(club_id: str, requester_id: str, rejecter: dict) -> dict:
    return {"message": "Join request rejected"}


def invite_user(club_id: str, invited_user_id: str, inviter: dict) -> dict:
    return {"message": "Invitation sent"}


def accept_invitation(club_id: str, user: dict) -> dict:
    return {"message": "Invitation accepted"}


def change_member_role(club_id: str, member_id: str, request: UpdateMemberRoleRequest, changer: dict) -> dict:
    return {"user_id": member_id, "username": "nika", "role": request.role, "since": sample_data.SAMPLE_TIME}


def remove_member(club_id: str, member_id: str, remover: dict) -> dict:
    return {"message": "Member removed"}


def get_club_leaderboard(club_id: str, speed: str, user: dict) -> dict:
    club = get_visible_club(club_id, user)
    entry = {
        "rank": 1,
        "user_id": sample_data.SAMPLE_USER_ID,
        "username": "astrida",
        "player_username": "DrNykterstein",
        "rating": 2905,
    }
    return {"club_id": club["id"], "speed": speed, "items": [entry]}
