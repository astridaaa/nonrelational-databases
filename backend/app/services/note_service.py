from datetime import datetime, timezone

from bson import ObjectId
from fastapi import BackgroundTasks, HTTPException
from pymongo import ASCENDING, DESCENDING, ReturnDocument
from pymongo.errors import DuplicateKeyError

from app import trace
from app.db.mongo_client import database, get_time_as_stored_in_mongo
from app.models.common import PageSettings
from app.models.notes import CreateCommentRequest, CreateNoteRequest, UpdateNoteRequest
from app.page_settings import build_page, count_skipped_items
from app.services.event_service import record_event
from app.services.friend_service import are_friends, are_within_two_friend_steps
from app.services.search_index_service import index_note, remove_note_from_search

NEWEST_FIRST = [("created_at", DESCENDING), ("_id", DESCENDING)]
OLDEST_COMMENTS_FIRST = [("created_at", ASCENDING), ("_id", ASCENDING)]
NOTE_FIELDS = [
    "game_id",
    "author_id",
    "author_username",
    "ply",
    "text",
    "comment_policy",
    "like_count",
    "comment_count",
    "created_at",
]
COMMENT_FIELDS = ["note_id", "author_id", "author_username", "text", "created_at"]
LIKE_FIELDS = {"_id": False, "note_id": True, "created_at": True}
REFUSED_COMMENT_MESSAGES = {
    "friends": "Only the author's friends can comment on this note",
    "friends_of_friends": "Only the author's friends and their friends can comment on this note",
    "nobody": "Only the author can comment on this note",
}


def build_note(document: dict) -> dict:
    return {
        "id": str(document["_id"]),
        "game_id": document["game_id"],
        "author_id": document["author_id"],
        "author_username": document["author_username"],
        "ply": document.get("ply"),
        "text": document["text"],
        "comment_policy": document["comment_policy"],
        "like_count": document["like_count"],
        "comment_count": document["comment_count"],
        "created_at": document["created_at"],
    }


def build_comment(document: dict) -> dict:
    return {
        "id": str(document["_id"]),
        "note_id": document["note_id"],
        "author_id": document["author_id"],
        "author_username": document["author_username"],
        "text": document["text"],
        "created_at": document["created_at"],
    }


def build_note_for_search(note: dict) -> dict:
    return {
        "id": note["id"],
        "text": note["text"],
        "game_id": note["game_id"],
        "author_username": note["author_username"],
        "created_at": note["created_at"],
    }


def find_game_ply_count(game_id: str) -> int:
    with trace.measure_database_call("mongo"):
        game = database.games.find_one({"_id": game_id}, {"ply_count": True})
    if game is None:
        raise HTTPException(status_code=404, detail="Game not found")
    return game["ply_count"]


def find_note_or_404(note_id: str) -> dict:
    if not ObjectId.is_valid(note_id):
        raise HTTPException(status_code=404, detail="Note not found")
    with trace.measure_database_call("mongo"):
        note = database.notes.find_one({"_id": ObjectId(note_id)})
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


def check_note_exists(note_id: str) -> None:
    if not ObjectId.is_valid(note_id):
        raise HTTPException(status_code=404, detail="Note not found")
    with trace.measure_database_call("mongo"):
        note = database.notes.find_one({"_id": ObjectId(note_id)}, {"_id": True})
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")


def check_is_note_author(note: dict, user: dict) -> None:
    if note["author_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Only the author can change or delete this note")


def list_game_notes(game_id: str, page_settings: PageSettings) -> dict:
    find_game_ply_count(game_id)
    with trace.measure_database_call("mongo"):
        cursor = database.notes.find({"game_id": game_id}).sort(NEWEST_FIRST)
        documents = list(cursor.skip(count_skipped_items(page_settings)).limit(page_settings.page_size))
        total = database.notes.count_documents({"game_id": game_id})
    return build_page([build_note(document) for document in documents], total, page_settings)


def check_ply_fits_game(ply: int | None, ply_count: int) -> None:
    if ply is None:
        return
    if ply > ply_count:
        raise HTTPException(status_code=400, detail=f"ply must be between 0 and {ply_count} for this game")


def create_note(game_id: str, author: dict, request: CreateNoteRequest, background_tasks: BackgroundTasks) -> dict:
    check_ply_fits_game(request.ply, find_game_ply_count(game_id))
    document = {
        "game_id": game_id,
        "author_id": author["id"],
        "author_username": author["username"],
        "ply": request.ply,
        "text": request.text,
        "comment_policy": request.comment_policy or author["default_comment_policy"],
        "like_count": 0,
        "comment_count": 0,
        "created_at": get_time_as_stored_in_mongo(),
    }
    with trace.measure_database_call("mongo"):
        database.notes.insert_one(document)
    note = build_note(document)
    background_tasks.add_task(record_event, "note_create", author["id"], "note", note["id"])
    background_tasks.add_task(index_note, build_note_for_search(note))
    return note


def get_note(note_id: str) -> dict:
    return build_note(find_note_or_404(note_id))


def check_note_changes_are_not_empty(changes: dict) -> None:
    for field_name, new_value in changes.items():
        if new_value is None:
            raise HTTPException(status_code=400, detail=f"{field_name} cannot be empty")


def update_note(note_id: str, author: dict, request: UpdateNoteRequest, background_tasks: BackgroundTasks) -> dict:
    note = find_note_or_404(note_id)
    check_is_note_author(note, author)
    changes = request.model_dump(exclude_unset=True)
    check_note_changes_are_not_empty(changes)
    if not changes:
        return build_note(note)
    with trace.measure_database_call("mongo"):
        updated_note = database.notes.find_one_and_update(
            {"_id": note["_id"]}, {"$set": changes}, return_document=ReturnDocument.AFTER
        )
    if updated_note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    background_tasks.add_task(index_note, build_note_for_search(build_note(updated_note)))
    return build_note(updated_note)


def delete_note(note_id: str, author: dict, background_tasks: BackgroundTasks) -> dict:
    note = find_note_or_404(note_id)
    check_is_note_author(note, author)
    with trace.measure_database_call("mongo"):
        database.notes.delete_one({"_id": note["_id"]})
        database.comments.delete_many({"note_id": note_id})
        database.likes.delete_many({"note_id": note_id})
    background_tasks.add_task(remove_note_from_search, note_id)
    return {"message": "Note deleted"}


def list_comments(note_id: str, page_settings: PageSettings) -> dict:
    check_note_exists(note_id)
    with trace.measure_database_call("mongo"):
        cursor = database.comments.find({"note_id": note_id}).sort(OLDEST_COMMENTS_FIRST)
        documents = list(cursor.skip(count_skipped_items(page_settings)).limit(page_settings.page_size))
        total = database.comments.count_documents({"note_id": note_id})
    return build_page([build_comment(document) for document in documents], total, page_settings)


def is_allowed_to_comment(note: dict, commenter_id: str) -> bool:
    author_id = note["author_id"]
    policy = note["comment_policy"]

    if commenter_id == author_id:
        return True
    if policy == "everyone":
        return True
    if policy == "friends":
        return are_friends(author_id, commenter_id)
    if policy == "friends_of_friends":
        return are_within_two_friend_steps(author_id, commenter_id)
    return False


def create_comment(note_id: str, author: dict, request: CreateCommentRequest, background_tasks: BackgroundTasks) -> dict:
    note = find_note_or_404(note_id)
    if not is_allowed_to_comment(note, author["id"]):
        raise HTTPException(status_code=403, detail=REFUSED_COMMENT_MESSAGES[note["comment_policy"]])
    document = {
        "note_id": note_id,
        "author_id": author["id"],
        "author_username": author["username"],
        "text": request.text,
        "created_at": get_time_as_stored_in_mongo(),
    }
    with trace.measure_database_call("mongo"):
        database.comments.insert_one(document)
        database.notes.update_one({"_id": note["_id"]}, {"$inc": {"comment_count": 1}})
    comment = build_comment(document)
    background_tasks.add_task(record_event, "comment_create", author["id"], "comment", comment["id"])
    return comment


def change_like_count(note_filter: dict, change: int) -> int:
    with trace.measure_database_call("mongo"):
        note = database.notes.find_one_and_update(
            note_filter, {"$inc": {"like_count": change}}, {"like_count": True}, return_document=ReturnDocument.AFTER
        )
    if note is None:
        return 0
    return max(note["like_count"], 0)


def like_note(note_id: str, user: dict, background_tasks: BackgroundTasks) -> dict:
    check_note_exists(note_id)
    like = {"note_id": note_id, "user_id": user["id"], "created_at": get_time_as_stored_in_mongo()}
    try:
        with trace.measure_database_call("mongo"):
            database.likes.insert_one(like)
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="You already liked this note")
    like_count = change_like_count({"_id": ObjectId(note_id)}, 1)
    background_tasks.add_task(record_event, "like", user["id"], "note", note_id)
    return {"note_id": note_id, "is_liked": True, "like_count": like_count}


def unlike_note(note_id: str, user: dict) -> dict:
    check_note_exists(note_id)
    with trace.measure_database_call("mongo"):
        result = database.likes.delete_one({"note_id": note_id, "user_id": user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="You have not liked this note")
    like_count = change_like_count({"_id": ObjectId(note_id)}, -1)
    return {"note_id": note_id, "is_liked": False, "like_count": like_count}


def find_my_notes(user_id: str) -> list:
    with trace.measure_database_call("mongo"):
        documents = list(database.notes.find({"author_id": user_id}, NOTE_FIELDS).sort(NEWEST_FIRST))
    return [build_note(document) for document in documents]


def find_my_comments(user_id: str) -> list:
    with trace.measure_database_call("mongo"):
        documents = list(database.comments.find({"author_id": user_id}, COMMENT_FIELDS).sort(NEWEST_FIRST))
    return [build_comment(document) for document in documents]


def find_my_likes(user_id: str) -> list:
    with trace.measure_database_call("mongo"):
        return list(database.likes.find({"user_id": user_id}, LIKE_FIELDS).sort(NEWEST_FIRST))


def export_my_data(current_user: dict) -> dict:
    return {
        "exported_at": datetime.now(timezone.utc),
        "notes": find_my_notes(current_user["id"]),
        "comments": find_my_comments(current_user["id"]),
        "likes": find_my_likes(current_user["id"]),
    }
