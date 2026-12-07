from fastapi import APIRouter, Depends

from app.current_user import get_current_user
from app.models.common import MessageResponse, PageSettings
from app.models.friends import (
    FriendListResponse,
    FriendRequestsResponse,
    FriendSuggestionsResponse,
    MutualFriendsResponse,
)
from app.page_settings import get_page_settings
from app.services import friend_service

router = APIRouter(prefix="/friends", tags=["Friends"])


@router.get("", response_model=FriendListResponse, summary="List my friends", description="Reads FRIEND relationships in Neo4j.")
def list_friends(
    page_settings: PageSettings = Depends(get_page_settings),
    current_user: dict = Depends(get_current_user),
):
    return friend_service.list_friends(current_user, page_settings)


@router.delete("/{user_id}", response_model=MessageResponse, summary="Remove a friend")
def remove_friend(user_id: str, current_user: dict = Depends(get_current_user)):
    return friend_service.remove_friend(current_user, user_id)


@router.get("/requests", response_model=FriendRequestsResponse, summary="List my incoming and outgoing friend requests")
def list_friend_requests(current_user: dict = Depends(get_current_user)):
    return friend_service.list_friend_requests(current_user)


@router.post("/requests/{user_id}", response_model=MessageResponse, status_code=201, summary="Send a friend request")
def send_friend_request(user_id: str, current_user: dict = Depends(get_current_user)):
    return friend_service.send_friend_request(current_user, user_id)


@router.post(
    "/requests/{user_id}/accept",
    response_model=MessageResponse,
    summary="Accept a friend request",
    description="A Redis lock stops the same request being accepted twice at the same time.",
)
def accept_friend_request(user_id: str, current_user: dict = Depends(get_current_user)):
    return friend_service.accept_friend_request(current_user, user_id)


@router.post("/requests/{user_id}/decline", response_model=MessageResponse, summary="Decline a friend request")
def decline_friend_request(user_id: str, current_user: dict = Depends(get_current_user)):
    return friend_service.decline_friend_request(current_user, user_id)


@router.get(
    "/suggestions",
    response_model=FriendSuggestionsResponse,
    summary="People I may know",
    description="Friends of my friends in Neo4j, ordered by the number of mutual friends.",
)
def get_friend_suggestions(current_user: dict = Depends(get_current_user)):
    return friend_service.get_friend_suggestions(current_user)


@router.get("/mutual/{user_id}", response_model=MutualFriendsResponse, summary="Mutual friends with another user")
def get_mutual_friends(user_id: str, current_user: dict = Depends(get_current_user)):
    return friend_service.get_mutual_friends(current_user, user_id)
