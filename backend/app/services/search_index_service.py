from elasticsearch import NotFoundError

from app import trace
from app.db.search_client import search_client

PUBLIC_VISIBILITY = "public"


def build_search_user(user: dict) -> dict:
    return {"username": user["username"], "display_name": user["display_name"]}


def build_search_note(note: dict) -> dict:
    return {
        "text": note["text"],
        "game_id": note["game_id"],
        "author_username": note["author_username"],
        "created_at": note["created_at"],
    }


def build_search_club(club: dict) -> dict:
    return {"name": club["name"], "description": club["description"]}


def save_search_document(index_name: str, document_id: str, document: dict) -> None:
    with trace.measure_database_call("elasticsearch"):
        search_client.index(index=index_name, id=document_id, document=document)


def delete_search_document(index_name: str, document_id: str) -> None:
    try:
        with trace.measure_database_call("elasticsearch"):
            search_client.delete(index=index_name, id=document_id)
    except NotFoundError:
        return None


def index_user(user: dict) -> None:
    save_search_document("users", user["id"], build_search_user(user))


def index_note(note: dict) -> None:
    save_search_document("notes", note["id"], build_search_note(note))


def remove_note_from_search(note_id: str) -> None:
    delete_search_document("notes", note_id)


def index_club(club: dict) -> None:
    if club["visibility"] != PUBLIC_VISIBILITY:
        return
    save_search_document("clubs", club["id"], build_search_club(club))


def remove_club_from_search(club_id: str) -> None:
    delete_search_document("clubs", club_id)
