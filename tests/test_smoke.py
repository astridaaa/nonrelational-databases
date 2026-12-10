import os
import uuid

import pytest
import requests

API_URL = os.environ.get("API_URL", "http://localhost:8000/api/v1")
TIMEOUT_SECONDS = 30
START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
EXPLORER_MOVE_LIMIT = 12
MISSPELLED_OPENING = "sicilain"
TEST_PASSWORD = "smoke-test-password"

REPORTS = {
    "R1": ("/reports/win-rate-by-opening", {}),
    "R2": ("/reports/rating-history", {"speed": "blitz", "interval": "month"}),
    "R3": ("/reports/game-length", {"group_by": "speed"}),
    "R4": ("/reports/accuracy", {"group_by": "month"}),
    "R5": ("/reports/activity", {"metric": "registrations", "interval": "week"}),
    "R6": ("/reports/community-averages", {}),
    "R7": ("/reports/activity-by-group", {"group_by": "age"}),
}


def send_get(path: str, parameters: dict | None = None, token: str | None = None) -> requests.Response:
    headers = {}
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    return requests.get(API_URL + path, params=parameters, headers=headers, timeout=TIMEOUT_SECONDS)


def send_post(path: str, body: dict) -> requests.Response:
    return requests.post(API_URL + path, json=body, timeout=TIMEOUT_SECONDS)


def read_ok_answer(path: str, parameters: dict | None = None) -> dict:
    response = send_get(path, parameters)
    assert response.status_code == 200, response.text
    return response.json()


def build_new_user() -> dict:
    username = f"smoke_{uuid.uuid4().hex[:12]}"
    return {
        "username": username,
        "email": f"{username}@smoke.chessgraph.test",
        "password": TEST_PASSWORD,
        "display_name": "Smoke Test",
        "birth_year": 2000,
        "country": "LT",
    }


@pytest.fixture(scope="session")
def lichess_game() -> dict:
    databases = read_ok_answer("/game-databases")["items"]
    database_ids = [game_database["id"] for game_database in databases]
    if "lichess" not in database_ids:
        pytest.skip("No Lichess games: run the Lichess import first (README.md)")
    games = read_ok_answer("/games", {"database_id": "lichess", "page_size": 1})["items"]
    assert games, "The lichess database has no games"
    return games[0]


def test_health_is_ok():
    answer = read_ok_answer("/health")
    assert answer["status"] == "ok", answer


def test_register_log_in_and_get_my_profile():
    new_user = build_new_user()
    registration = send_post("/auth/register", new_user)
    assert registration.status_code == 201, registration.text

    login = send_post("/auth/login", {"username": new_user["username"], "password": TEST_PASSWORD})
    assert login.status_code == 200, login.text

    profile = send_get("/me", token=login.json()["token"])
    assert profile.status_code == 200, profile.text
    assert profile.json()["username"] == new_user["username"]
    assert "password_hash" not in profile.json()


def test_games_list_is_paged_and_has_no_moves():
    answer = read_ok_answer("/games", {"page_size": 5})
    assert answer["page"] == 1
    assert len(answer["items"]) <= 5
    assert answer["total"] >= len(answer["items"])
    for game in answer["items"]:
        assert "moves" not in game
        assert "evaluations" not in game


def test_explorer_start_position(lichess_game):
    answer = read_ok_answer("/openings/explorer", {"fen": START_FEN, "database_id": "lichess"})
    assert answer["total_games"] > 0
    assert len(answer["moves"]) == EXPLORER_MOVE_LIMIT

    shown_games = [move["games"] for move in answer["moves"]]
    assert shown_games == sorted(shown_games, reverse=True)
    assert answer["total_games"] >= sum(shown_games)
    assert answer["total_games"] == answer["white_wins"] + answer["draws"] + answer["black_wins"]


def test_search_finds_games_despite_a_typo(lichess_game):
    parameters = {"type": "games", "query": MISSPELLED_OPENING, "database_id": "lichess"}
    answer = read_ok_answer("/search", parameters)
    assert answer["total"] > 0
    assert "[[Sicilian" in str([game["highlights"] for game in answer["items"]])
    assert answer["facets"]["database_id"][0]["value"] == "lichess"


def test_search_suggestions(lichess_game):
    answer = read_ok_answer("/search/suggestions", {"type": "games", "query": "sici"})
    assert answer["items"]
    for name in answer["items"]:
        assert "sici" in name.lower()


def test_player_page_and_statistics(lichess_game):
    username = lichess_game["white"]["username"]

    player = read_ok_answer(f"/players/{username}")
    assert player["games_count"] > 0

    statistics = read_ok_answer(f"/players/{username}/statistics")
    assert statistics["games"] > 0
    assert statistics["games"] == statistics["wins"] + statistics["draws"] + statistics["losses"]


@pytest.mark.parametrize("report_name", list(REPORTS))
def test_report_answers(report_name, lichess_game):
    path, parameters = REPORTS[report_name]
    parameters = dict(parameters)
    if report_name in ("R1", "R2"):
        parameters["player"] = lichess_game["white"]["username"]
    answer = read_ok_answer(path, parameters)
    if report_name == "R6":
        assert answer["users"] > 0
        return
    assert isinstance(answer["items"], list)


def test_cache_miss_then_hit():
    parameters = {"type": "games", "query": f"smoke{uuid.uuid4().hex[:12]}"}
    first = send_get("/search", parameters)
    second = send_get("/search", parameters)
    assert first.headers["X-Cache"] == "MISS"
    assert second.headers["X-Cache"] == "HIT"
    assert "elasticsearch" in first.headers["X-DB-Trace"]
    assert "elasticsearch" not in second.headers["X-DB-Trace"]
    assert first.json() == second.json()


@pytest.mark.parametrize(
    "path, parameters, expected_status",
    [
        ("/openings/explorer", {"fen": "not a position", "database_id": "lichess"}, 400),
        ("/search", {"page": 1000, "page_size": 100}, 400),
        ("/leaderboard", {"speed": "slow"}, 400),
        ("/player-path", {"start_player": "same_name", "end_player": "same_name"}, 400),
        ("/games/no_such_game", {}, 404),
        ("/players/no_such_player_for_smoke_test", {}, 404),
        ("/me", {}, 401),
    ],
)
def test_error_answers(path, parameters, expected_status):
    response = send_get(path, parameters)
    assert response.status_code == expected_status, response.text
    assert isinstance(response.json()["detail"], str)
