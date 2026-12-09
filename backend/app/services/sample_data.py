from datetime import datetime, timezone

from app.models.common import PageSettings

SAMPLE_USER_ID = "6750a1f2c3d4e5f6a7b8c9d0"
SAMPLE_FRIEND_ID = "6750a1f2c3d4e5f6a7b8c9d1"
SAMPLE_OTHER_USER_ID = "6750a1f2c3d4e5f6a7b8c9d2"
SAMPLE_GAME_ID = "q7ZvsdUF"
SAMPLE_NOTE_ID = "6750a1f2c3d4e5f6a7b8c9e0"
SAMPLE_COMMENT_ID = "6750a1f2c3d4e5f6a7b8c9f0"
SAMPLE_PUBLIC_CLUB_ID = "6750a1f2c3d4e5f6a7b8ca00"
SAMPLE_MY_PRIVATE_CLUB_ID = "6750a1f2c3d4e5f6a7b8ca01"
SAMPLE_OTHER_PRIVATE_CLUB_ID = "6750a1f2c3d4e5f6a7b8ca02"
SAMPLE_TIME = datetime(2026, 12, 1, 18, 30, tzinfo=timezone.utc)


def build_page(items: list, page_settings: PageSettings) -> dict:
    return {
        "page": page_settings.page,
        "page_size": page_settings.page_size,
        "total": len(items),
        "items": items,
    }


def build_sample_short_user(user_id: str, username: str) -> dict:
    return {"user_id": user_id, "username": username, "display_name": username.capitalize()}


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


def build_sample_member(user_id: str, username: str, role: str) -> dict:
    return {"user_id": user_id, "username": username, "role": role, "since": SAMPLE_TIME}


def build_sample_club(club_id: str, name: str, description: str, visibility: str, members: list) -> dict:
    return {
        "id": club_id,
        "name": name,
        "description": description,
        "visibility": visibility,
        "owner_id": members[0]["user_id"],
        "created_at": SAMPLE_TIME,
        "members": members,
    }


def build_sample_clubs() -> list:
    astrida_owner = build_sample_member(SAMPLE_USER_ID, "astrida", "owner")
    nika_moderator = build_sample_member(SAMPLE_FRIEND_ID, "nika", "moderator")
    nika_owner = build_sample_member(SAMPLE_FRIEND_ID, "nika", "owner")
    jonas_member = build_sample_member(SAMPLE_OTHER_USER_ID, "jonas", "member")
    public_club = build_sample_club(
        SAMPLE_PUBLIC_CLUB_ID, "Vilnius Caro-Kann Club", "We study the Caro-Kann Defense together.", "public",
        [astrida_owner, nika_moderator],
    )
    my_private_club = build_sample_club(
        SAMPLE_MY_PRIVATE_CLUB_ID, "Astrida's Study Group", "Private endgame practice.", "private",
        [astrida_owner],
    )
    other_private_club = build_sample_club(
        SAMPLE_OTHER_PRIVATE_CLUB_ID, "Nika's Training Group", "Private blitz training.", "private",
        [nika_owner, jonas_member],
    )
    return [public_club, my_private_club, other_private_club]


def find_sample_club(club_id: str) -> dict | None:
    for club in build_sample_clubs():
        if club["id"] == club_id:
            return club
    return None
