import os
import uuid

import chess
import pytest
import requests

API_URL = os.environ.get("API_URL", "http://localhost:8000/api/v1")
TIMEOUT_SECONDS = 30
START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
EXPLORER_MOVE_LIMIT = 12
MISSPELLED_OPENING = "sicilain"
DEEP_PLY = 50
POSITION_GAMES_PAGE_SIZE = 10
ITALIAN_ORDER = ["e4", "e5", "Nf3", "Nc6", "Bc4"]
ITALIAN_OTHER_ORDER = ["Nf3", "Nc6", "e4", "e5", "Bc4"]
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


def build_fen_after(moves: list) -> str:
    board = chess.Board()
    for san in moves:
        board.push_san(san)
    return board.fen()


def read_position_games(fen: str, page_size: int = POSITION_GAMES_PAGE_SIZE) -> dict:
    parameters = {"fen": fen, "database_id": "lichess", "page_size": page_size}
    return read_ok_answer("/position-games", parameters)


@pytest.fixture(scope="session")
def long_lichess_game(lichess_game) -> dict:
    games = read_ok_answer("/games", {"database_id": "lichess", "page_size": 100})["items"]
    long_games = [game for game in games if game["ply_count"] > DEEP_PLY]
    assert long_games, f"No game in the newest 100 is longer than {DEEP_PLY} half-moves"
    return read_ok_answer(f"/games/{long_games[0]['id']}")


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


def test_explorer_counts_moves_after_move_20(long_lichess_game):
    moves = long_lichess_game["moves"]
    answer = read_ok_answer("/openings/explorer", {"fen": build_fen_after(moves[:DEEP_PLY]), "database_id": "lichess"})
    assert answer["total_games"] >= 1
    assert moves[DEEP_PLY] in [move["san"] for move in answer["moves"]]


def test_position_games_start_position(lichess_game):
    answer = read_position_games(START_FEN)
    games_total = read_ok_answer("/games", {"database_id": "lichess", "page_size": 1})["total"]
    assert answer["total"] == games_total
    assert len(answer["items"]) == POSITION_GAMES_PAGE_SIZE
    dates = [game["played_at"] for game in answer["items"]]
    assert dates == sorted(dates, reverse=True)
    for game in answer["items"]:
        assert game["ply"] == 0
        assert "position_keys" not in game
        assert "moves" not in game


def test_position_games_find_the_game_at_its_ply(long_lichess_game):
    moves = long_lichess_game["moves"]
    answer = read_position_games(build_fen_after(moves[:DEEP_PLY]), page_size=100)
    found = [game for game in answer["items"] if game["id"] == long_lichess_game["id"]]
    assert len(found) == 1
    assert found[0]["ply"] <= DEEP_PLY
    assert build_fen_after(moves[:found[0]["ply"]]).split(" ")[:4] == build_fen_after(moves[:DEEP_PLY]).split(" ")[:4]


def test_position_games_are_the_same_for_two_move_orders(lichess_game):
    first = read_position_games(build_fen_after(ITALIAN_ORDER), page_size=100)
    second = read_position_games(build_fen_after(ITALIAN_OTHER_ORDER), page_size=100)
    assert first["total"] > 0
    assert first == second
    for game in first["items"]:
        assert game["ply"] == len(ITALIAN_ORDER)


def test_position_games_cache_hit(lichess_game):
    send_get("/position-games", {"fen": START_FEN, "database_id": "lichess", "page_size": 3})
    second = send_get("/position-games", {"fen": START_FEN, "database_id": "lichess", "page_size": 3})
    assert second.headers["X-Cache"] == "HIT"
    assert "mongo" not in second.headers["X-DB-Trace"]


def test_game_answers_never_contain_position_keys(lichess_game):
    assert "position_keys" not in read_ok_answer(f"/games/{lichess_game['id']}")
    for game in read_ok_answer("/games", {"page_size": 5})["items"]:
        assert "position_keys" not in game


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
        ("/position-games", {"fen": "not a position", "database_id": "lichess"}, 400),
        ("/position-games", {"fen": START_FEN, "database_id": "lichess", "page": 101, "page_size": 100}, 400),
        ("/position-games", {"fen": START_FEN, "database_id": "no_such_database"}, 404),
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
