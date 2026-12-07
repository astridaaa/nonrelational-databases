from datetime import date

from app.models.common import PageSettings
from app.services import sample_data


def list_games(page_settings: PageSettings) -> dict:
    games = [sample_data.build_sample_game_summary(sample_data.SAMPLE_GAME_ID)]
    return sample_data.build_page(games, page_settings)


def get_game(game_id: str) -> dict:
    return sample_data.build_sample_game_detail(game_id)


def list_trending_games() -> dict:
    game = sample_data.build_sample_game_summary(sample_data.SAMPLE_GAME_ID)
    trending_game = {"game": game, "views_today": 17}
    return {"date": date.today().isoformat(), "items": [trending_game]}
