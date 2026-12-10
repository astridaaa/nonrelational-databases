from datetime import date

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request

from app.current_user import get_optional_current_user
from app.models.common import PageSettings, Speed
from app.models.search import GameFilters, GameResult, SearchResponse, SearchType, SuggestionResponse
from app.page_settings import get_page_settings
from app.services import search_service

router = APIRouter(tags=["Search"])

QUERY_MAX_LENGTH = 200
ECO_CODE_PATTERN = "^[A-E][0-9]{2}$"


def get_game_filters(
    database_id: str | None = None,
    result: GameResult | None = None,
    eco_code: str | None = Query(default=None, pattern=ECO_CODE_PATTERN),
    opening_name: str | None = Query(default=None, max_length=QUERY_MAX_LENGTH),
    speed: Speed | None = None,
    min_rating: int | None = Query(default=None, ge=0),
    max_rating: int | None = Query(default=None, ge=0),
    played_from: date | None = None,
    played_to: date | None = None,
) -> GameFilters:
    return GameFilters(
        database_id=database_id,
        result=result,
        eco_code=eco_code,
        opening_name=opening_name,
        speed=speed,
        min_rating=min_rating,
        max_rating=max_rating,
        played_from=played_from,
        played_to=played_to,
    )


@router.get(
    "/search",
    response_model=SearchResponse,
    summary="Full-text search",
    description=(
        "Searches one Elasticsearch index chosen by `type`: `games`, `players`, `users`, `clubs` (public clubs only) "
        "or `notes`. The words in `query` are matched over several fields at once with typo tolerance "
        "(fuzziness AUTO with the first letter kept, every word must match): games `white`, `black` and `opening_name`; players `username`; "
        "users `username` and `display_name`; clubs `name` and `description`; notes `text` and `author_username`. "
        "An empty `query` matches everything, so games can be browsed with filters only. "
        "The game filters (`database_id`, `result`, `eco_code`, `opening_name`, `speed`, `min_rating` and "
        "`max_rating` for both players, `played_from` and `played_to` as YYYY-MM-DD, both days included) are "
        "Elasticsearch filters and are ignored for the other types. Games also answer `facets`: counts per game "
        "database, result, speed and the 10 most common opening names, counted with the filters applied. "
        "Every item has `highlights`: for each matched field the whole value with the matched words between "
        "`[[` and `]]`. Game items have the fields of the games list (`rating_change` is always null). "
        "Paged with `page` and `page_size`; `page * page_size` above 10000 answers 400. "
        "At most 60 searches per minute per user (or per IP when not logged in), then 429 with `Retry-After`. "
        "Answers are cached in Redis for 60 seconds under `cache:search:{query_hash}`, so `X-Cache` shows MISS "
        "and then HIT; if Redis is down the search runs without the cache and the limit. "
        "Login is optional: a valid token links the `search` event to the user. "
        "Elasticsearch down answers 503."
    ),
)
def search(
    request: Request,
    background_tasks: BackgroundTasks,
    query: str = Query(default="", max_length=QUERY_MAX_LENGTH),
    search_type: SearchType = Query(default="games", alias="type"),
    filters: GameFilters = Depends(get_game_filters),
    page_settings: PageSettings = Depends(get_page_settings),
    searcher: dict | None = Depends(get_optional_current_user),
):
    client_host = request.client.host
    return search_service.search(search_type, query, filters, page_settings, searcher, client_host, background_tasks)


@router.get(
    "/search/suggestions",
    response_model=SuggestionResponse,
    summary="Search suggestions while typing",
    description=(
        "Answers at most 8 different names that have a word starting with the typed letters, "
        "most common first. Uses the edge n-gram `suggest` subfields in Elasticsearch, without wildcards. "
        "Games suggest opening names, players usernames, users usernames and display names, "
        "clubs names (public clubs only) and notes the usernames of their authors. "
        "A `query` with fewer than 2 letters answers an empty list. Elasticsearch down answers 503."
    ),
)
def get_search_suggestions(
    query: str = Query(default="", max_length=QUERY_MAX_LENGTH),
    search_type: SearchType = Query(default="games", alias="type"),
):
    return search_service.find_suggestions(search_type, query)
