from datetime import datetime

from pydantic import BaseModel, Field

from app.models.common import CommentPolicy, PageInfo


class CreateNoteRequest(BaseModel):
    ply: int | None = Field(default=None, ge=0)
    text: str = Field(min_length=1, max_length=5000)
    comment_policy: CommentPolicy | None = None


class UpdateNoteRequest(BaseModel):
    text: str | None = Field(default=None, min_length=1, max_length=5000)
    comment_policy: CommentPolicy | None = None


class Note(BaseModel):
    id: str
    game_id: str
    author_id: str
    author_username: str
    ply: int | None
    text: str
    comment_policy: CommentPolicy
    like_count: int
    comment_count: int
    created_at: datetime


class NoteListResponse(PageInfo):
    items: list[Note]


class CreateCommentRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class Comment(BaseModel):
    id: str
    note_id: str
    author_id: str
    author_username: str
    text: str
    created_at: datetime


class CommentListResponse(PageInfo):
    items: list[Comment]


class LikeResponse(BaseModel):
    note_id: str
    is_liked: bool
    like_count: int
