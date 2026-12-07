from fastapi import APIRouter, Depends

from app.current_user import get_current_user
from app.models.clubs import (
    ClubDetail,
    ClubLeaderboardResponse,
    ClubListResponse,
    ClubMember,
    CreateClubRequest,
    JoinRequestListResponse,
    UpdateMemberRoleRequest,
)
from app.models.common import MessageResponse, PageSettings, Speed
from app.page_settings import get_page_settings
from app.services import club_service

router = APIRouter(prefix="/clubs", tags=["Clubs"])


@router.get("", response_model=ClubListResponse, summary="List public clubs")
def list_clubs(page_settings: PageSettings = Depends(get_page_settings)):
    return club_service.list_public_clubs(page_settings)


@router.post(
    "",
    response_model=ClubDetail,
    status_code=201,
    summary="Create a club",
    description="Saves the club in MongoDB and the owner's MEMBER_OF relationship in Neo4j.",
)
def create_club(request: CreateClubRequest, current_user: dict = Depends(get_current_user)):
    return club_service.create_club(current_user, request)


@router.get(
    "/mine",
    response_model=ClubListResponse,
    summary="List clubs I am a member of",
    description="Public and private clubs where I have a MEMBER_OF relationship in Neo4j.",
)
def list_my_clubs(
    page_settings: PageSettings = Depends(get_page_settings),
    current_user: dict = Depends(get_current_user),
):
    return club_service.list_my_clubs(current_user, page_settings)


@router.get(
    "/invitations",
    response_model=ClubListResponse,
    summary="List clubs that invited me",
    description="Clubs with an INVITED relationship from me in Neo4j.",
)
def list_my_invitations(
    page_settings: PageSettings = Depends(get_page_settings),
    current_user: dict = Depends(get_current_user),
):
    return club_service.list_my_invitations(current_user, page_settings)


@router.get(
    "/{club_id}",
    response_model=ClubDetail,
    summary="Get a club with its members",
    description="A private club is visible only to its members. Everyone else gets 404.",
)
def get_club(club_id: str, current_user: dict = Depends(get_current_user)):
    return club_service.get_club(club_id, current_user)


@router.delete("/{club_id}", response_model=MessageResponse, summary="Delete a club (owner only)")
def delete_club(club_id: str, current_user: dict = Depends(get_current_user)):
    return club_service.delete_club(club_id, current_user)


@router.get(
    "/{club_id}/join-requests",
    response_model=JoinRequestListResponse,
    summary="List join requests (owner and moderators)",
)
def list_join_requests(club_id: str, current_user: dict = Depends(get_current_user)):
    return club_service.list_join_requests(club_id, current_user)


@router.post("/{club_id}/join-requests", response_model=MessageResponse, status_code=201, summary="Ask to join a club")
def create_join_request(club_id: str, current_user: dict = Depends(get_current_user)):
    return club_service.create_join_request(club_id, current_user)


@router.post(
    "/{club_id}/join-requests/{user_id}/approve",
    response_model=MessageResponse,
    summary="Approve a join request (owner and moderators)",
    description="A Redis lock stops two moderators approving the same request at the same time.",
)
def approve_join_request(club_id: str, user_id: str, current_user: dict = Depends(get_current_user)):
    return club_service.approve_join_request(club_id, user_id, current_user)


@router.post(
    "/{club_id}/join-requests/{user_id}/reject",
    response_model=MessageResponse,
    summary="Reject a join request (owner and moderators)",
)
def reject_join_request(club_id: str, user_id: str, current_user: dict = Depends(get_current_user)):
    return club_service.reject_join_request(club_id, user_id, current_user)


@router.post("/{club_id}/invitations/accept", response_model=MessageResponse, summary="Accept an invitation to a club")
def accept_invitation(club_id: str, current_user: dict = Depends(get_current_user)):
    return club_service.accept_invitation(club_id, current_user)


@router.post(
    "/{club_id}/invitations/{user_id}",
    response_model=MessageResponse,
    status_code=201,
    summary="Invite a user (owner and moderators)",
)
def invite_user(club_id: str, user_id: str, current_user: dict = Depends(get_current_user)):
    return club_service.invite_user(club_id, user_id, current_user)


@router.patch("/{club_id}/members/{user_id}", response_model=ClubMember, summary="Change a member's role (owner only)")
def change_member_role(
    club_id: str,
    user_id: str,
    request: UpdateMemberRoleRequest,
    current_user: dict = Depends(get_current_user),
):
    return club_service.change_member_role(club_id, user_id, request, current_user)


@router.delete(
    "/{club_id}/members/{user_id}",
    response_model=MessageResponse,
    summary="Remove a member, or leave the club",
    description=(
        "The owner can remove anyone except themselves. A moderator can remove ordinary members only. "
        "Any member or moderator can remove themselves to leave the club. The owner cannot leave and must delete the club instead."
    ),
)
def remove_member(club_id: str, user_id: str, current_user: dict = Depends(get_current_user)):
    return club_service.remove_member(club_id, user_id, current_user)


@router.get(
    "/{club_id}/leaderboard",
    response_model=ClubLeaderboardResponse,
    summary="Club rating leaderboard",
    description="Members with a linked player, ranked by rating. Cached in Redis for 5 minutes. A private club's leaderboard is visible only to its members.",
)
def get_club_leaderboard(club_id: str, speed: Speed = "blitz", current_user: dict = Depends(get_current_user)):
    return club_service.get_club_leaderboard(club_id, speed, current_user)
