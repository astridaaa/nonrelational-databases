from datetime import datetime, timezone

SAMPLE_USER_ID = "6750a1f2c3d4e5f6a7b8c9d0"
SAMPLE_FRIEND_ID = "6750a1f2c3d4e5f6a7b8c9d1"
SAMPLE_GAME_ID = "q7ZvsdUF"
SAMPLE_NOTE_ID = "6750a1f2c3d4e5f6a7b8c9e0"
SAMPLE_COMMENT_ID = "6750a1f2c3d4e5f6a7b8c9f0"
SAMPLE_TIME = datetime(2026, 12, 1, 18, 30, tzinfo=timezone.utc)


def build_sample_note(note_id: str, game_id: str) -> dict:
    return {
        "id": note_id,
        "game_id": game_id,
        "author_id": SAMPLE_USER_ID,
        "author_username": "astrida",
        "ply": 5,
        "text": "Black develops the light-squared bishop before playing e6.",
        "comment_policy": "friends_of_friends",
        "like_count": 3,
        "comment_count": 1,
        "created_at": SAMPLE_TIME,
    }


def build_sample_comment(comment_id: str, note_id: str) -> dict:
    return {
        "id": comment_id,
        "note_id": note_id,
        "author_id": SAMPLE_FRIEND_ID,
        "author_username": "nika",
        "text": "Good point, Bf5 is the main idea of the Advance Variation.",
        "created_at": SAMPLE_TIME,
    }
