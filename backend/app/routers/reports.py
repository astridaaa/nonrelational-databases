from datetime import date

from fastapi import APIRouter, Depends, Query

from app.models.common import Speed
from app.models.reports import (
    AccuracyGroup,
    AccuracyResponse,
    GameLengthGroup,
    GameLengthResponse,
    RatingHistoryResponse,
    ReportDates,
    ReportInterval,
    WinRateByOpeningResponse,
)
from app.services import report_service

router = APIRouter(tags=["Reports"])

PLAYER_MAX_LENGTH = 100
REPORT_RULES = (
    "Optional `played_from` and `played_to` (YYYY-MM-DD, both days included) limit the games by `played_at` "
    "with an Elasticsearch `range` filter; `played_from` after `played_to` answers 400. "
    "Unknown parameter values answer 400. The answer is cached in Redis for 5 minutes under "
    "`cache:report:{name}:{params_hash}`, so `X-Cache` shows MISS and then HIT; if Redis is down the report "
    "is answered without the cache. Elasticsearch down answers 503."
)


def get_report_dates(played_from: date | None = None, played_to: date | None = None) -> ReportDates:
    return ReportDates(played_from=played_from, played_to=played_to)


@router.get(
    "/reports/win-rate-by-opening",
    response_model=WinRateByOpeningResponse,
    summary="R1: win rate per opening for a player",
    description=(
        "One Elasticsearch request on `player_games`: a `term` filter on `player`, a `terms` aggregation on the "
        "opening name with `min_doc_count` 5 (openings with at least 5 games, at most 50, most played first) and "
        "a `terms` aggregation on `outcome` inside each opening. `win_rate` is wins divided by games, in percent. "
        + REPORT_RULES
    ),
)
def get_win_rate_by_opening(
    player: str = Query(min_length=1, max_length=PLAYER_MAX_LENGTH),
    dates: ReportDates = Depends(get_report_dates),
):
    return report_service.get_win_rate_by_opening(player, dates)


@router.get(
    "/reports/rating-history",
    response_model=RatingHistoryResponse,
    summary="R2: rating over time for a player and one speed",
    description=(
        "One Elasticsearch request on `player_games`: `term` filters on `player` and `speed`, a `date_histogram` "
        "on `played_at` with `interval` `day`, `week` (weeks start on Monday) or `month`, and the average rating "
        "of the player in each period. Periods without games are left out. `period_start` is the first day of "
        "the period. " + REPORT_RULES
    ),
)
def get_rating_history(
    player: str = Query(min_length=1, max_length=PLAYER_MAX_LENGTH),
    speed: Speed = "blitz",
    interval: ReportInterval = "day",
    dates: ReportDates = Depends(get_report_dates),
):
    return report_service.get_rating_history(player, speed, interval, dates)


@router.get(
    "/reports/game-length",
    response_model=GameLengthResponse,
    summary="R3: average game length",
    description=(
        "Average game length in moves (`ply_count / 2`) and the number of games. `group_by=all` gives one line "
        "for all games; `opening` and `speed` give the 20 largest groups from the Elasticsearch `games` index "
        "(one document per game); `player` gives the 20 players with the most games from `player_games` "
        "(Lichess games only). One request with an `avg` aggregation, inside a `terms` aggregation when grouped. "
        + REPORT_RULES
    ),
)
def get_game_length(group_by: GameLengthGroup = "all", dates: ReportDates = Depends(get_report_dates)):
    return report_service.get_game_length(group_by, dates)


@router.get(
    "/reports/accuracy",
    response_model=AccuracyResponse,
    summary="R4: average accuracy",
    description=(
        "Average accuracy (Lichess formula, 0 to 100) and the number of games that have an accuracy, from "
        "Elasticsearch `player_games` with an `exists` filter on `accuracy`. `player` is optional: with it only "
        "that player's games count. `group_by=player` gives the 20 players with the most such games, `opening` "
        "the 20 most played openings, `month` one line per month (`YYYY-MM`, months without games left out). "
        + REPORT_RULES
    ),
)
def get_accuracy(
    player: str | None = Query(default=None, min_length=1, max_length=PLAYER_MAX_LENGTH),
    group_by: AccuracyGroup = "month",
    dates: ReportDates = Depends(get_report_dates),
):
    return report_service.get_accuracy(player, group_by, dates)
