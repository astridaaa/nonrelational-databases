from fastapi import APIRouter, Depends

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
from app.services import account_service

router = APIRouter(tags=["Accounts"])


@router.post(
    "/auth/register",
    response_model=LoginResponse,
    status_code=201,
    summary="Create an account",
    description="Creates a user in MongoDB and starts a session in Redis, so the new user is logged in at once.",
)
def register(request: RegisterRequest):
    return account_service.register_user(request)


@router.post(
    "/auth/login",
    response_model=LoginResponse,
    summary="Log in",
    description="Checks the password and returns a session token. Send it as `Authorization: Bearer <token>`.",
)
def login(request: LoginRequest):
    return account_service.log_in_user(request)


@router.post(
    "/auth/logout",
    response_model=MessageResponse,
    summary="Log out",
    description="Deletes the session from Redis.",
)
def logout(token: str = Depends(get_current_token)):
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
    description="Changes display name, birth year, country, linked player or default comment policy.",
)
def update_me(request: UpdateMyProfileRequest, current_user: dict = Depends(get_current_user)):
    return account_service.update_my_profile(current_user, request)


@router.get(
    "/me/export",
    response_model=MyDataExport,
    summary="Download my data",
    description="Returns all my notes, comments and likes from MongoDB.",
)
def export_me(current_user: dict = Depends(get_current_user)):
    return account_service.export_my_data(current_user)


@router.get(
    "/users/{user_id}",
    response_model=PublicUser,
    summary="Get a user's public profile",
    description="Returns public fields only, never email or password.",
)
def get_user(user_id: str):
    return account_service.get_public_user(user_id)
