from fastapi import APIRouter, BackgroundTasks, Depends, Request

from app.current_user import get_current_token, get_current_user
from app.models.accounts import (
    LoginRequest,
    LoginResponse,
    MyDataExport,
    MyProfile,
    PublicUser,
    RegisterRequest,
    UpdateMyProfileRequest,
)
from app.models.common import MessageResponse
from app.services import account_service, note_service

router = APIRouter(tags=["Accounts"])


@router.post(
    "/auth/register",
    response_model=LoginResponse,
    status_code=201,
    summary="Create an account",
    description="Creates a user in MongoDB and a `User` node in Neo4j (linked to the player if `player_username` is a known player), and starts a session in Redis, so the new user is logged in at once. Answers 409 if the username or email is taken.",
)
def register(request: RegisterRequest, background_tasks: BackgroundTasks):
    return account_service.register_user(request, background_tasks)


@router.post(
    "/auth/login",
    response_model=LoginResponse,
    summary="Log in",
    description="Checks the password against the bcrypt hash in MongoDB and stores a 24 hour session in Redis. Send the token as `Authorization: Bearer <token>`. Answers 401 for a wrong username or password. At most 10 attempts per minute from one IP address (counted in Redis), after that 429 with a `Retry-After` header.",
)
def login(request: LoginRequest, http_request: Request, background_tasks: BackgroundTasks):
    return account_service.log_in_user(request, http_request.client.host, background_tasks)


@router.post(
    "/auth/logout",
    response_model=MessageResponse,
    summary="Log out",
    description="Deletes the session from Redis.",
)
def logout(token: str = Depends(get_current_token), current_user: dict = Depends(get_current_user)):
    return account_service.log_out_user(token)


@router.get(
    "/me",
    response_model=MyProfile,
    summary="Get my profile",
    description="Returns the logged-in user from MongoDB.",
)
def get_me(current_user: dict = Depends(get_current_user)):
    return account_service.get_my_profile(current_user)


@router.patch(
    "/me",
    response_model=MyProfile,
    summary="Update my profile",
    description="Changes only the fields that are sent: display name, birth year, country, linked player or default comment policy. Changing the linked player updates `PLAYS_AS` in Neo4j.",
)
def update_me(
    request: UpdateMyProfileRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
):
    return account_service.update_my_profile(current_user, request, background_tasks)


@router.get(
    "/me/export",
    response_model=MyDataExport,
    summary="Download my data",
    description="Returns all my notes, comments and likes from MongoDB, newest first. Each list is one query on an index that starts with my user id, so no data of other users is read.",
)
def export_me(current_user: dict = Depends(get_current_user)):
    return note_service.export_my_data(current_user)


@router.get(
    "/users/{user_id}",
    response_model=PublicUser,
    summary="Get a user's public profile",
    description="Returns public fields only, never email or password.",
)
def get_user(user_id: str):
    return account_service.get_public_user(user_id)
