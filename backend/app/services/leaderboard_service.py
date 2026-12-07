def get_rating_leaderboard(speed: str) -> dict:
    entries = [
        {"rank": 1, "player_username": "DrNykterstein", "rating": 2905},
        {"rank": 2, "player_username": "penguingim1", "rating": 2870},
    ]
    return {"speed": speed, "items": entries}
