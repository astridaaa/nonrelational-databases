import hashlib
import json

from fastapi import BackgroundTasks, HTTPException
from redis.exceptions import RedisError

from app import trace
from app.db.redis_client import redis_client
from app.db.search_client import SUGGESTION_MIN_LETTERS, search_client
from app.models.common import PageSettings
from app.models.search import GameFilters
from app.page_settings import build_page, count_skipped_items
from app.services.event_service import record_event
from app.services.rate_limit_service import check_rate_limit

SEARCH_CACHE_SECONDS = 60
SEARCH_RATE_LIMIT = 60
SEARCH_RESULT_WINDOW = 10000
SUGGESTION_LIMIT = 8
FACET_SIZE = 10
FUZZY_PREFIX_LENGTH = 1
HIGHLIGHT_START = "[["
HIGHLIGHT_END = "]]"

SEARCH_FIELDS = {
    "games": ["white", "black", "opening_name"],
    "players": ["username"],
    "users": ["username", "display_name"],
    "clubs": ["name", "description"],
    "notes": ["text", "author_username"],
}

SOURCE_FIELDS = {
    "games": [
        "database_id", "white", "black", "white_rating", "black_rating", "result",
        "eco_code", "opening_name", "speed", "played_at", "ply_count",
    ],
    "players": ["username", "ratings", "games_count"],
    "users": ["username", "display_name"],
    "clubs": ["name", "description"],
    "notes": ["text", "game_id", "author_username", "created_at"],
}

BROWSE_SORTS = {
    "games": [{"played_at": {"order": "desc", "missing": "_last"}}],
    "players": [{"games_count": {"order": "desc"}}],
    "users": [{"username.keyword": {"order": "asc"}}],
    "clubs": [{"name.keyword": {"order": "asc"}}],
    "notes": [{"created_at": {"order": "desc"}}],
}

SUGGESTION_FIELDS = {
    "games": ["opening_name"],
    "players": ["username"],
    "users": ["username", "display_name"],
    "clubs": ["name"],
    "notes": ["author_username"],
}

FACET_FIELDS = {
    "database_id": "database_id",
    "result": "result",
    "speed": "speed",
    "opening_name": "opening_name.keyword",
}


def check_search_window(page_settings: PageSettings) -> None:
    if page_settings.page * page_settings.page_size > SEARCH_RESULT_WINDOW:
        raise HTTPException(status_code=400, detail=f"Only the first {SEARCH_RESULT_WINDOW} results can be paged through")


def check_game_filters(filters: GameFilters) -> None:
    has_both_ratings = filters.min_rating is not None and filters.max_rating is not None
    if has_both_ratings and filters.min_rating > filters.max_rating:
        raise HTTPException(status_code=400, detail="min_rating must not be above max_rating")
    has_both_dates = filters.played_from is not None and filters.played_to is not None
    if has_both_dates and filters.played_from > filters.played_to:
        raise HTTPException(status_code=400, detail="played_from must not be after played_to")


def find_searcher_id(user: dict | None, client_host: str) -> str:
    if user is None:
        return client_host
    return user["id"]


def count_search_attempt(searcher_id: str) -> None:
    try:
        check_rate_limit("search", searcher_id, SEARCH_RATE_LIMIT)
    except RedisError:
        return None


def build_text_query(search_type: str, query_text: str) -> list:
    if not query_text:
        return []
    multi_match = {
        "query": query_text,
        "fields": SEARCH_FIELDS[search_type],
        "fuzziness": "AUTO",
        "prefix_length": FUZZY_PREFIX_LENGTH,
        "operator": "and",
    }
    return [{"multi_match": multi_match}]


def build_rating_filters(filters: GameFilters) -> list:
    rating_range = {}
    if filters.min_rating is not None:
        rating_range["gte"] = filters.min_rating
    if filters.max_rating is not None:
        rating_range["lte"] = filters.max_rating
    if not rating_range:
        return []
    return [{"range": {"white_rating": rating_range}}, {"range": {"black_rating": rating_range}}]


def build_date_filters(filters: GameFilters) -> list:
    date_range = {}
    if filters.played_from is not None:
        date_range["gte"] = filters.played_from.isoformat()
    if filters.played_to is not None:
        date_range["lte"] = f"{filters.played_to.isoformat()}||/d"
    if not date_range:
        return []
    return [{"range": {"played_at": date_range}}]


def build_game_filters(filters: GameFilters) -> list:
    term_values = {
        "database_id": filters.database_id,
        "result": filters.result,
        "eco_code": filters.eco_code,
        "opening_name.keyword": filters.opening_name,
        "speed": filters.speed,
    }
    clauses = []
    for field_name, value in term_values.items():
        if value is not None:
            clauses.append({"term": {field_name: value}})
    return clauses + build_rating_filters(filters) + build_date_filters(filters)


def build_sort(search_type: str, query_text: str) -> list:
    if not query_text:
        return BROWSE_SORTS[search_type]
    return ["_score"] + BROWSE_SORTS[search_type]


def build_highlight(search_type: str) -> dict:
    fields = {}
    for field_name in SEARCH_FIELDS[search_type]:
        fields[field_name] = {"number_of_fragments": 0}
    return {"pre_tags": [HIGHLIGHT_START], "post_tags": [HIGHLIGHT_END], "fields": fields}


def build_facet_aggregations() -> dict:
    aggregations = {}
    for facet_name, field_name in FACET_FIELDS.items():
        aggregations[facet_name] = {"terms": {"field": field_name, "size": FACET_SIZE}}
    return aggregations


def build_search_body(search_type: str, query_text: str, filters: GameFilters, page_settings: PageSettings) -> dict:
    filter_clauses = []
    if search_type == "games":
        filter_clauses = build_game_filters(filters)
    body = {
        "query": {"bool": {"must": build_text_query(search_type, query_text), "filter": filter_clauses}},
        "from": count_skipped_items(page_settings),
        "size": page_settings.page_size,
        "_source": SOURCE_FIELDS[search_type],
        "sort": build_sort(search_type, query_text),
        "highlight": build_highlight(search_type),
        "track_total_hits": True,
    }
    if search_type == "games":
        body["aggs"] = build_facet_aggregations()
    return body


def build_game_player(source: dict, color: str) -> dict:
    return {"username": source.get(color) or "unknown", "rating": source.get(f"{color}_rating"), "rating_change": None}


def build_game_result(hit: dict) -> dict:
    source = hit["_source"]
    return {
        "id": hit["_id"],
        "database_id": source["database_id"],
        "white": build_game_player(source, "white"),
        "black": build_game_player(source, "black"),
        "result": source["result"],
        "speed": source.get("speed"),
        "played_at": source.get("played_at"),
        "eco_code": source.get("eco_code"),
        "opening_name": source.get("opening_name"),
        "ply_count": source["ply_count"],
        "highlights": hit.get("highlight", {}),
    }


def build_player_result(hit: dict) -> dict:
    source = hit["_source"]
    return {
        "username": source["username"],
        "ratings": source.get("ratings", {}),
        "games_count": source.get("games_count", 0),
        "highlights": hit.get("highlight", {}),
    }


def build_user_result(hit: dict) -> dict:
    source = hit["_source"]
    return {
        "id": hit["_id"],
        "username": source["username"],
        "display_name": source["display_name"],
        "highlights": hit.get("highlight", {}),
    }


def build_club_result(hit: dict) -> dict:
    source = hit["_source"]
    return {
        "id": hit["_id"],
        "name": source["name"],
        "description": source["description"],
        "highlights": hit.get("highlight", {}),
    }


def build_note_result(hit: dict) -> dict:
    source = hit["_source"]
    return {
        "id": hit["_id"],
        "game_id": source["game_id"],
        "author_username": source["author_username"],
        "text": source["text"],
        "created_at": source["created_at"],
        "highlights": hit.get("highlight", {}),
    }


RESULT_BUILDERS = {
    "games": build_game_result,
    "players": build_player_result,
    "users": build_user_result,
    "clubs": build_club_result,
    "notes": build_note_result,
}


def build_facets(aggregations: dict | None) -> dict | None:
    if aggregations is None:
        return None
    facets = {}
    for facet_name in FACET_FIELDS:
        buckets = aggregations[facet_name]["buckets"]
        facets[facet_name] = [{"value": bucket["key"], "count": bucket["doc_count"]} for bucket in buckets]
    return facets


def find_search_answer(search_type: str, query_text: str, filters: GameFilters, page_settings: PageSettings) -> dict:
    body = build_search_body(search_type, query_text, filters, page_settings)
    with trace.measure_database_call("elasticsearch"):
        response = search_client.search(index=search_type, body=body)
    build_result = RESULT_BUILDERS[search_type]
    items = [build_result(hit) for hit in response["hits"]["hits"]]
    answer = build_page(items, response["hits"]["total"]["value"], page_settings)
    answer["type"] = search_type
    answer["facets"] = build_facets(response.get("aggregations"))
    return answer


def build_search_cache_key(search_type: str, query_text: str, filters: GameFilters, page_settings: PageSettings) -> str:
    parameters = {"type": search_type, "query": query_text.lower(), "page": page_settings.page, "page_size": page_settings.page_size}
    parameters.update(filters.model_dump(mode="json"))
    parameters_text = json.dumps(parameters, sort_keys=True)
    query_hash = hashlib.sha256(parameters_text.encode("utf-8")).hexdigest()
    return f"cache:search:{query_hash}"


def read_cached_search(cache_key: str) -> dict | None:
    with trace.measure_database_call("redis"):
        cached_text = redis_client.get(cache_key)
    if cached_text is None:
        return None
    return json.loads(cached_text)


def save_search_to_cache(cache_key: str, answer: dict) -> None:
    try:
        with trace.measure_database_call("redis"):
            redis_client.set(cache_key, json.dumps(answer), ex=SEARCH_CACHE_SECONDS)
    except RedisError:
        return None


def find_search_answer_with_cache(search_type: str, query_text: str, filters: GameFilters, page_settings: PageSettings) -> dict:
    cache_key = build_search_cache_key(search_type, query_text, filters, page_settings)
    try:
        cached_answer = read_cached_search(cache_key)
    except RedisError:
        return find_search_answer(search_type, query_text, filters, page_settings)
    trace.record_cache_result(cached_answer is not None)
    if cached_answer is not None:
        return cached_answer
    answer = find_search_answer(search_type, query_text, filters, page_settings)
    save_search_to_cache(cache_key, answer)
    return answer


def search(
    search_type: str,
    query_text: str,
    filters: GameFilters,
    page_settings: PageSettings,
    searcher: dict | None,
    client_host: str,
    background_tasks: BackgroundTasks,
) -> dict:
    check_search_window(page_settings)
    check_game_filters(filters)
    count_search_attempt(find_searcher_id(searcher, client_host))
    answer = find_search_answer_with_cache(search_type, query_text.strip(), filters, page_settings)
    searcher_id = None
    if searcher is not None:
        searcher_id = searcher["id"]
    background_tasks.add_task(record_event, "search", searcher_id, None, None)
    return answer


def build_suggestion_body(search_type: str, query_text: str) -> dict:
    should = []
    aggregations = {}
    for field_name in SUGGESTION_FIELDS[search_type]:
        match = {"match": {f"{field_name}.suggest": {"query": query_text, "operator": "and"}}}
        names = {"terms": {"field": f"{field_name}.keyword", "size": SUGGESTION_LIMIT}}
        should.append(match)
        aggregations[field_name] = {"filter": match, "aggs": {"names": names}}
    query = {"bool": {"should": should, "minimum_should_match": 1}}
    return {"query": query, "size": 0, "aggs": aggregations}


def add_new_names(names: list, buckets: list) -> None:
    for bucket in buckets:
        if bucket["key"] not in names:
            names.append(bucket["key"])


def find_suggestions(search_type: str, query_text: str) -> dict:
    query_text = query_text.strip()
    if len(query_text) < SUGGESTION_MIN_LETTERS:
        return {"items": []}
    body = build_suggestion_body(search_type, query_text)
    with trace.measure_database_call("elasticsearch"):
        response = search_client.search(index=search_type, body=body)
    names = []
    for field_name in SUGGESTION_FIELDS[search_type]:
        add_new_names(names, response["aggregations"][field_name]["names"]["buckets"])
    return {"items": names[:SUGGESTION_LIMIT]}
