from datetime import datetime

from pydantic import BaseModel, Field

from app.models.common import CommentPolicy
from app.models.notes import Comment, Note


USERNAME_PATTERN = r"^[A-Za-z0-9_-]+$"
EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
COUNTRY_PATTERN = r"^[A-Za-z]{2}$"


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=30, pattern=USERNAME_PATTERN)
    email: str = Field(min_length=3, max_length=200, pattern=EMAIL_PATTERN)
    password: str = Field(min_length=8, max_length=72)
    display_name: str = Field(min_length=1, max_length=60)
    birth_year: int = Field(ge=1900, le=2026)
    country: str = Field(pattern=COUNTRY_PATTERN)
    player_username: str | None = Field(default=None, min_length=1, max_length=50)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=30)
    password: str = Field(min_length=1, max_length=200)


class MyProfile(BaseModel):
    id: str
    username: str
    email: str
    display_name: str
    birth_year: int
    country: str
    player_username: str | None
    default_comment_policy: CommentPolicy
    created_at: datetime


class LoginResponse(BaseModel):
    token: str
    user: MyProfile


class UpdateMyProfileRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=60)
    birth_year: int | None = Field(default=None, ge=1900, le=2026)
    country: str | None = Field(default=None, pattern=COUNTRY_PATTERN)
    player_username: str | None = Field(default=None, min_length=1, max_length=50)
    default_comment_policy: CommentPolicy | None = None


class PublicUser(BaseModel):
    id: str
    username: str
    display_name: str
    country: str
    player_username: str | None


class ExportedLike(BaseModel):
    note_id: str
    created_at: datetime


class MyDataExport(BaseModel):
    exported_at: datetime
    notes: list[Note]
    comments: list[Comment]
    likes: list[ExportedLike]
