from datetime import datetime, timezone

from fastapi import HTTPException

from app.models.accounts import LoginRequest, RegisterRequest, UpdateMyProfileRequest
from app.services import sample_data

PROFILE_FIELDS_THAT_CAN_BE_EMPTY = ["player_username"]


def register_user(request: RegisterRequest) -> dict:
    user = sample_data.build_sample_user()
    user["username"] = request.username
    user["email"] = request.email
    user["display_name"] = request.display_name
    user["birth_year"] = request.birth_year
    user["country"] = request.country
    user["player_username"] = None
    return {"token": sample_data.SAMPLE_TOKEN, "user": user}


def log_in_user(request: LoginRequest) -> dict:
    user = sample_data.build_sample_user()
    user["username"] = request.username
    return {"token": sample_data.SAMPLE_TOKEN, "user": user}


def log_out_user(token: str) -> dict:
    return {"message": "Logged out"}


def get_my_profile(current_user: dict) -> dict:
    return current_user


def check_profile_changes_are_not_empty(changes: dict) -> None:
    for field_name, new_value in changes.items():
        if new_value is None and field_name not in PROFILE_FIELDS_THAT_CAN_BE_EMPTY:
            raise HTTPException(status_code=400, detail=f"{field_name} cannot be empty")


def update_my_profile(current_user: dict, request: UpdateMyProfileRequest) -> dict:
    updated_user = dict(current_user)
    changes = request.model_dump(exclude_unset=True)
    check_profile_changes_are_not_empty(changes)
    for field_name, new_value in changes.items():
        updated_user[field_name] = new_value
    return updated_user


def get_public_user(user_id: str) -> dict:
    return sample_data.build_sample_public_user(user_id)


def export_my_data(current_user: dict) -> dict:
    note = sample_data.build_sample_note(sample_data.SAMPLE_NOTE_ID, sample_data.SAMPLE_GAME_ID)
    comment = sample_data.build_sample_comment(sample_data.SAMPLE_COMMENT_ID, sample_data.SAMPLE_NOTE_ID)
    comment["author_id"] = current_user["id"]
    comment["author_username"] = current_user["username"]
    like = {"note_id": sample_data.SAMPLE_NOTE_ID, "created_at": sample_data.SAMPLE_TIME}
    return {
        "exported_at": datetime.now(timezone.utc),
        "notes": [note],
        "comments": [comment],
        "likes": [like],
    }
