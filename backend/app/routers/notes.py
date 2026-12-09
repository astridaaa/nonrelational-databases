from fastapi import APIRouter, BackgroundTasks, Depends

from app.current_user import get_current_user
from app.models.common import MessageResponse, PageSettings
from app.models.notes import (
    Comment,
    CommentListResponse,
    CreateCommentRequest,
    CreateNoteRequest,
    LikeResponse,
    Note,
    NoteListResponse,
    UpdateNoteRequest,
)
from app.page_settings import get_page_settings
from app.services import note_service

router = APIRouter(tags=["Notes"])


@router.get(
    "/games/{game_id}/notes",
    response_model=NoteListResponse,
    summary="List notes on a game",
    description="Returns the notes of one game from MongoDB, newest first. Login is not needed. Answers 404 if the game does not exist.",
)
def list_game_notes(game_id: str, page_settings: PageSettings = Depends(get_page_settings)):
    return note_service.list_game_notes(game_id, page_settings)


@router.post(
    "/games/{game_id}/notes",
    response_model=Note,
    status_code=201,
    summary="Write a note on a game",
    description=(
        "`ply` is optional and must be between 0 and the game's number of half-moves (else 400). "
        "If `comment_policy` is missing, the user's default policy is used. Answers 404 if the game does not exist."
    ),
)
def create_note(
    game_id: str,
    request: CreateNoteRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
):
    return note_service.create_note(game_id, current_user, request, background_tasks)


@router.get("/notes/{note_id}", response_model=Note, summary="Get one note", description="Reads one note from MongoDB. Login is not needed.")
def get_note(note_id: str):
    return note_service.get_note(note_id)


@router.patch(
    "/notes/{note_id}",
    response_model=Note,
    summary="Edit my note",
    description="Only the author can change the text or the comment policy (else 403). Only the fields that are sent change; null gives 400.",
)
def update_note(
    note_id: str,
    request: UpdateNoteRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
):
    return note_service.update_note(note_id, current_user, request, background_tasks)


@router.delete(
    "/notes/{note_id}",
    response_model=MessageResponse,
    summary="Delete my note",
    description="Deletes the note with its comments and likes from MongoDB and Elasticsearch.",
)
def delete_note(note_id: str, background_tasks: BackgroundTasks, current_user: dict = Depends(get_current_user)):
    return note_service.delete_note(note_id, current_user, background_tasks)


@router.get(
    "/notes/{note_id}/comments",
    response_model=CommentListResponse,
    summary="List comments on a note",
    description="Returns the comments of one note from MongoDB, oldest first. Login is not needed.",
)
def list_comments(note_id: str, page_settings: PageSettings = Depends(get_page_settings)):
    return note_service.list_comments(note_id, page_settings)


@router.post(
    "/notes/{note_id}/comments",
    response_model=Comment,
    status_code=201,
    summary="Comment on a note",
    description=(
        "Allowed by the note's comment policy at the moment of commenting: the author always, everyone, "
        "friends (a FRIEND relationship in Neo4j), friends of friends (1 or 2 FRIEND steps in Neo4j) or nobody. Refused with 403."
    ),
)
def create_comment(
    note_id: str,
    request: CreateCommentRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
):
    return note_service.create_comment(note_id, current_user, request, background_tasks)


@router.post(
    "/notes/{note_id}/like",
    response_model=LikeResponse,
    summary="Like a note",
    description="A unique MongoDB index allows one like per user per note; a second like answers 409. `like_count` grows only when the like was saved.",
)
def like_note(note_id: str, background_tasks: BackgroundTasks, current_user: dict = Depends(get_current_user)):
    return note_service.like_note(note_id, current_user, background_tasks)


@router.delete(
    "/notes/{note_id}/like",
    response_model=LikeResponse,
    summary="Remove my like",
    description="Deletes my like and lowers `like_count` by one. Answers 404 if I had not liked the note.",
)
def unlike_note(note_id: str, current_user: dict = Depends(get_current_user)):
    return note_service.unlike_note(note_id, current_user)
