from datetime import date

from app.models.common import PageSettings
from app.services import sample_data


def list_games(database_id: str | None, page_settings: PageSettings) -> dict:
    games = []
    for game in sample_data.build_sample_game_summaries():
        if database_id is None or game["database_id"] == database_id:
            games.append(game)
    return sample_data.build_page(games, page_settings)


def get_game(game_id: str, viewer: dict | None) -> dict:
    if game_id == sample_data.SAMPLE_MASTERS_GAME_ID:
        return sample_data.build_sample_masters_game_detail(game_id)
    return sample_data.build_sample_game_detail(game_id)


def list_trending_games() -> dict:
    game = sample_data.build_sample_game_summary(sample_data.SAMPLE_GAME_ID)
    trending_game = {"game": game, "views_today": 17}
    return {"date": date.today().isoformat(), "items": [trending_game]}
