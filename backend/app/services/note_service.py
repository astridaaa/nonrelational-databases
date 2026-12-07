from datetime import datetime, timezone

from fastapi import HTTPException

from app.models.common import PageSettings
from app.models.notes import CreateCommentRequest, CreateNoteRequest, UpdateNoteRequest
from app.services import sample_data


def list_game_notes(game_id: str, page_settings: PageSettings) -> dict:
    notes = [sample_data.build_sample_note(sample_data.SAMPLE_NOTE_ID, game_id)]
    return sample_data.build_page(notes, page_settings)


def create_note(game_id: str, author: dict, request: CreateNoteRequest) -> dict:
    note = sample_data.build_sample_note(sample_data.SAMPLE_NOTE_ID, game_id)
    note["author_id"] = author["id"]
    note["author_username"] = author["username"]
    note["ply"] = request.ply
    note["text"] = request.text
    note["comment_policy"] = request.comment_policy or author["default_comment_policy"]
    note["like_count"] = 0
    note["comment_count"] = 0
    note["created_at"] = datetime.now(timezone.utc)
    return note


def get_note(note_id: str) -> dict:
    return sample_data.build_sample_note(note_id, sample_data.SAMPLE_GAME_ID)


def check_note_changes_are_not_empty(changes: dict) -> None:
    for field_name, new_value in changes.items():
        if new_value is None:
            raise HTTPException(status_code=400, detail=f"{field_name} cannot be empty")


def update_note(note_id: str, author: dict, request: UpdateNoteRequest) -> dict:
    note = sample_data.build_sample_note(note_id, sample_data.SAMPLE_GAME_ID)
    changes = request.model_dump(exclude_unset=True)
    check_note_changes_are_not_empty(changes)
    for field_name, new_value in changes.items():
        note[field_name] = new_value
    return note


def delete_note(note_id: str, author: dict) -> dict:
    return {"message": "Note deleted"}


def list_comments(note_id: str, page_settings: PageSettings) -> dict:
    comments = [sample_data.build_sample_comment(sample_data.SAMPLE_COMMENT_ID, note_id)]
    return sample_data.build_page(comments, page_settings)


def create_comment(note_id: str, author: dict, request: CreateCommentRequest) -> dict:
    comment = sample_data.build_sample_comment(sample_data.SAMPLE_COMMENT_ID, note_id)
    comment["author_id"] = author["id"]
    comment["author_username"] = author["username"]
    comment["text"] = request.text
    comment["created_at"] = datetime.now(timezone.utc)
    return comment


def like_note(note_id: str, user: dict) -> dict:
    return {"note_id": note_id, "is_liked": True, "like_count": 4}


def unlike_note(note_id: str, user: dict) -> dict:
    return {"note_id": note_id, "is_liked": False, "like_count": 3}
