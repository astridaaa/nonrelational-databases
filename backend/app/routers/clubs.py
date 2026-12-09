from fastapi import APIRouter, BackgroundTasks, Depends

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
from app.services import club_member_service, club_service

router = APIRouter(prefix="/clubs", tags=["Clubs"])

HIDDEN_PRIVATE_CLUB_TEXT = "A private club answers 404 to everyone who is not a member."


@router.get(
    "",
    response_model=ClubListResponse,
    summary="List public clubs",
    description="Public clubs from MongoDB, newest first. Member counts come from Neo4j in one query for the whole page. Login is not needed.",
)
def list_clubs(page_settings: PageSettings = Depends(get_page_settings)):
    return club_service.list_public_clubs(page_settings)


@router.post(
    "",
    response_model=ClubDetail,
    status_code=201,
    summary="Create a club",
    description="Saves the club in MongoDB and the Club node with the owner's MEMBER_OF relationship in Neo4j. Answers 503 if Neo4j fails.",
)
def create_club(request: CreateClubRequest, background_tasks: BackgroundTasks, current_user: dict = Depends(get_current_user)):
    return club_service.create_club(current_user, request, background_tasks)


@router.get(
    "/mine",
    response_model=ClubListResponse,
    summary="List clubs I am a member of",
    description="Public and private clubs where I have a MEMBER_OF relationship in Neo4j, newest membership first.",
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
    description="Clubs with an INVITED relationship from me in Neo4j, including private clubs: the invitation lets me see them.",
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
    description="The club from MongoDB and its members from Neo4j: owner first, then moderators, then members. " + HIDDEN_PRIVATE_CLUB_TEXT,
)
def get_club(club_id: str, current_user: dict = Depends(get_current_user)):
    return club_service.get_club(club_id, current_user)


@router.delete(
    "/{club_id}",
    response_model=MessageResponse,
    summary="Delete a club (owner only)",
    description="Deletes the club from MongoDB, its node with all memberships, requests and invitations from Neo4j, and its leaderboard cache from Redis.",
)
def delete_club(club_id: str, background_tasks: BackgroundTasks, current_user: dict = Depends(get_current_user)):
    return club_service.delete_club(club_id, current_user, background_tasks)


@router.get(
    "/{club_id}/join-requests",
    response_model=JoinRequestListResponse,
    summary="List join requests (owner and moderators)",
    description="Pending JOIN_REQUEST relationships in Neo4j. " + HIDDEN_PRIVATE_CLUB_TEXT,
)
def list_join_requests(club_id: str, current_user: dict = Depends(get_current_user)):
    return club_member_service.list_join_requests(club_id, current_user)


@router.post(
    "/{club_id}/join-requests",
    response_model=MessageResponse,
    status_code=201,
    summary="Ask to join a public club",
    description="Creates one JOIN_REQUEST in Neo4j. Answers 409 if I am already a member, already asked, or already invited.",
)
def create_join_request(club_id: str, current_user: dict = Depends(get_current_user)):
    return club_member_service.create_join_request(club_id, current_user)


@router.post(
    "/{club_id}/join-requests/{user_id}/approve",
    response_model=MessageResponse,
    summary="Approve a join request (owner and moderators)",
    description="A Redis lock stops two moderators approving the same request at the same time (409). One Neo4j query makes the user a member and deletes the request and any invitation.",
)
def approve_join_request(
    club_id: str,
    user_id: str,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
):
    return club_member_service.approve_join_request(club_id, user_id, current_user, background_tasks)


@router.post(
    "/{club_id}/join-requests/{user_id}/reject",
    response_model=MessageResponse,
    summary="Reject a join request (owner and moderators)",
    description="Deletes the JOIN_REQUEST in Neo4j. Answers 404 if there is none.",
)
def reject_join_request(club_id: str, user_id: str, current_user: dict = Depends(get_current_user)):
    return club_member_service.reject_join_request(club_id, user_id, current_user)


@router.post(
    "/{club_id}/invitations/accept",
    response_model=MessageResponse,
    summary="Accept an invitation to a club",
    description="Works for private clubs too, because the invitation lets me see the club. Answers 404 if I have no invitation.",
)
def accept_invitation(club_id: str, background_tasks: BackgroundTasks, current_user: dict = Depends(get_current_user)):
    return club_member_service.accept_invitation(club_id, current_user, background_tasks)


@router.post(
    "/{club_id}/invitations/{user_id}",
    response_model=MessageResponse,
    status_code=201,
    summary="Invite a user (owner and moderators)",
    description="Creates one INVITED relationship in Neo4j. Answers 404 for an unknown user and 409 if the user is already a member or invited.",
)
def invite_user(club_id: str, user_id: str, current_user: dict = Depends(get_current_user)):
    return club_member_service.invite_user(club_id, user_id, current_user)


@router.patch(
    "/{club_id}/members/{user_id}",
    response_model=ClubMember,
    summary="Change a member's role (owner only)",
    description="Makes a member a moderator or a moderator a member. The owner's role and your own role cannot be changed.",
)
def change_member_role(
    club_id: str,
    user_id: str,
    request: UpdateMemberRoleRequest,
    current_user: dict = Depends(get_current_user),
):
    return club_member_service.change_member_role(club_id, user_id, request, current_user)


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
    return club_member_service.remove_member(club_id, user_id, current_user)


@router.get(
    "/{club_id}/leaderboard",
    response_model=ClubLeaderboardResponse,
    summary="Club rating leaderboard",
    description=(
        "Members with a linked player (Neo4j), ranked by their rating for the speed (MongoDB `players`). "
        "Cached in Redis for 5 minutes; the visibility check comes first. " + HIDDEN_PRIVATE_CLUB_TEXT
    ),
)
def get_club_leaderboard(club_id: str, speed: Speed = "blitz", current_user: dict = Depends(get_current_user)):
    return club_service.get_club_leaderboard(club_id, speed, current_user)
