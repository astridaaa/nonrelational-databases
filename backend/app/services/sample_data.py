from datetime import datetime, timezone

from app.models.common import PageSettings

SAMPLE_TOKEN = "sample-token"
SAMPLE_USER_ID = "6750a1f2c3d4e5f6a7b8c9d0"
SAMPLE_FRIEND_ID = "6750a1f2c3d4e5f6a7b8c9d1"
SAMPLE_OTHER_USER_ID = "6750a1f2c3d4e5f6a7b8c9d2"
SAMPLE_GAME_ID = "q7ZvsdUF"
SAMPLE_MASTERS_GAME_ID = "5f1c2b9e8d7a6f5e4d3c2b1a0f9e8d7c6b5a4f3e"
SAMPLE_NOTE_ID = "6750a1f2c3d4e5f6a7b8c9e0"
SAMPLE_COMMENT_ID = "6750a1f2c3d4e5f6a7b8c9f0"
SAMPLE_PUBLIC_CLUB_ID = "6750a1f2c3d4e5f6a7b8ca00"
SAMPLE_MY_PRIVATE_CLUB_ID = "6750a1f2c3d4e5f6a7b8ca01"
SAMPLE_OTHER_PRIVATE_CLUB_ID = "6750a1f2c3d4e5f6a7b8ca02"
SAMPLE_TIME = datetime(2026, 12, 1, 18, 30, tzinfo=timezone.utc)
SAMPLE_GAME_TIME = datetime(2024, 1, 15, 20, 5, tzinfo=timezone.utc)


def build_page(items: list, page_settings: PageSettings) -> dict:
    return {
        "page": page_settings.page,
        "page_size": page_settings.page_size,
        "total": len(items),
        "items": items,
    }


def build_sample_user() -> dict:
    return {
        "id": SAMPLE_USER_ID,
        "username": "astrida",
        "email": "astrida@example.com",
        "display_name": "Astrida",
        "birth_year": 2000,
        "country": "LT",
        "player_username": "DrNykterstein",
        "default_comment_policy": "everyone",
        "created_at": SAMPLE_TIME,
    }


def build_sample_public_user(user_id: str) -> dict:
    return {
        "id": user_id,
        "username": "nika",
        "display_name": "Nika",
        "country": "LT",
        "player_username": None,
    }


def build_sample_short_user(user_id: str, username: str) -> dict:
    return {"user_id": user_id, "username": username, "display_name": username.capitalize()}


def build_sample_game_summary(game_id: str) -> dict:
    return {
        "id": game_id,
        "database_id": "lichess",
        "white": {"username": "DrNykterstein", "rating": 2905, "rating_change": 6},
        "black": {"username": "penguingim1", "rating": 2870, "rating_change": -6},
        "result": "1-0",
        "speed": "blitz",
        "played_at": SAMPLE_GAME_TIME,
        "eco_code": "B12",
        "opening_name": "Caro-Kann Defense: Advance Variation",
        "ply_count": 12,
    }


def build_sample_game_detail(game_id: str) -> dict:
    game = build_sample_game_summary(game_id)
    game["termination"] = "Normal"
    game["time_control"] = "180+0"
    game["moves"] = ["e4", "c6", "d4", "d5", "e5", "Bf5", "Nf3", "e6", "Be2", "c5", "Be3", "Nd7"]
    game["evaluations"] = [30, 40, 35, 40, 30, 35, 30, 30, 25, 40, 35, 40]
    game["accuracy"] = {"white": 91.2, "black": 84.7}
    game["view_count"] = 42
    return game


def build_sample_masters_game_summary(game_id: str) -> dict:
    return {
        "id": game_id,
        "database_id": "masters",
        "white": {"username": "Petrauskas, Jonas", "rating": None, "rating_change": None},
        "black": {"username": "Kazlauskas, Tomas", "rating": None, "rating_change": None},
        "result": "1/2-1/2",
        "speed": None,
        "played_at": None,
        "eco_code": None,
        "opening_name": None,
        "ply_count": 12,
    }


def build_sample_masters_game_detail(game_id: str) -> dict:
    game = build_sample_masters_game_summary(game_id)
    game["termination"] = None
    game["time_control"] = None
    game["moves"] = ["d4", "d5", "c4", "e6", "Nc3", "Nf6", "Bg5", "Be7", "e3", "O-O", "Nf3", "Nbd7"]
    game["evaluations"] = []
    game["accuracy"] = None
    game["view_count"] = 5
    return game


def build_sample_game_summaries() -> list:
    lichess_game = build_sample_game_summary(SAMPLE_GAME_ID)
    masters_game = build_sample_masters_game_summary(SAMPLE_MASTERS_GAME_ID)
    return [lichess_game, masters_game]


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
