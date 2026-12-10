from fastapi import HTTPException
from redis.exceptions import RedisError

from app import trace
from app.db.search_client import search_client
from app.models.reports import ReportDates
from app.services.cache_service import build_parameters_hash, read_cached_answer, save_answer_to_cache

REPORT_CACHE_SECONDS = 300
MIN_OPENING_GAMES = 5
OPENING_REPORT_LIMIT = 50
REPORT_GROUP_LIMIT = 20
OUTCOME_NAMES = ["win", "draw", "loss"]
GROUP_FIELDS = {"player": "player", "opening": "opening_name.keyword", "speed": "speed"}
GAME_LENGTH_INDEXES = {"all": "games", "opening": "games", "speed": "games", "player": "player_games"}
DATE_FORMATS = {"day": "yyyy-MM-dd", "week": "yyyy-MM-dd", "month": "yyyy-MM"}


def check_report_dates(dates: ReportDates) -> None:
    has_both_dates = dates.played_from is not None and dates.played_to is not None
    if has_both_dates and dates.played_from > dates.played_to:
        raise HTTPException(status_code=400, detail="played_from must not be after played_to")


def build_report_parameters(dates: ReportDates, values: dict) -> dict:
    check_report_dates(dates)
    parameters = dates.model_dump(mode="json")
    parameters.update(values)
    return parameters


def build_played_at_filter(parameters: dict) -> list:
    date_range = {}
    if parameters["played_from"] is not None:
        date_range["gte"] = parameters["played_from"]
    if parameters["played_to"] is not None:
        date_range["lte"] = f"{parameters['played_to']}||/d"
    if not date_range:
        return []
    return [{"range": {"played_at": date_range}}]


def build_report_filters(parameters: dict, term_field_names: list) -> list:
    clauses = []
    for field_name in term_field_names:
        value = parameters.get(field_name)
        if value is not None:
            clauses.append({"term": {field_name: value}})
    return clauses + build_played_at_filter(parameters)


def build_report_body(filters: list, aggregations: dict) -> dict:
    return {"size": 0, "track_total_hits": False, "query": {"bool": {"filter": filters}}, "aggs": aggregations}


def build_group_aggregation(group_by: str, sub_aggregations: dict) -> dict:
    if group_by == "month":
        histogram = {"field": "played_at", "calendar_interval": "month", "format": DATE_FORMATS["month"], "min_doc_count": 1}
        return {"date_histogram": histogram, "aggs": sub_aggregations}
    terms = {"field": GROUP_FIELDS[group_by], "size": REPORT_GROUP_LIMIT}
    return {"terms": terms, "aggs": sub_aggregations}


def read_bucket_name(bucket: dict) -> str:
    return bucket.get("key_as_string", bucket["key"])


def count_outcomes(outcome_buckets: list) -> dict:
    counts = {}
    for outcome_name in OUTCOME_NAMES:
        counts[outcome_name] = 0
    for bucket in outcome_buckets:
        counts[bucket["key"]] = bucket["doc_count"]
    return counts


def build_win_rate_body(parameters: dict) -> dict:
    outcomes = {"terms": {"field": "outcome", "size": len(OUTCOME_NAMES)}}
    terms = {"field": "opening_name.keyword", "size": OPENING_REPORT_LIMIT, "min_doc_count": MIN_OPENING_GAMES}
    aggregations = {"openings": {"terms": terms, "aggs": {"outcomes": outcomes}}}
    return build_report_body(build_report_filters(parameters, ["player"]), aggregations)


def build_opening_win_rate(bucket: dict) -> dict:
    counts = count_outcomes(bucket["outcomes"]["buckets"])
    games = bucket["doc_count"]
    return {
        "opening_name": bucket["key"],
        "games": games,
        "wins": counts["win"],
        "draws": counts["draw"],
        "losses": counts["loss"],
        "win_rate": round(100 * counts["win"] / games, 1),
    }


def read_win_rate_items(aggregations: dict, parameters: dict) -> list:
    return [build_opening_win_rate(bucket) for bucket in aggregations["openings"]["buckets"]]


def build_rating_history_body(parameters: dict) -> dict:
    interval = parameters["interval"]
    histogram = {"field": "played_at", "calendar_interval": interval, "format": DATE_FORMATS[interval], "min_doc_count": 1}
    periods = {"date_histogram": histogram, "aggs": {"average_rating": {"avg": {"field": "rating"}}}}
    filters = build_report_filters(parameters, ["player", "speed"]) + [{"exists": {"field": "rating"}}]
    return build_report_body(filters, {"periods": periods})


def build_rating_point(bucket: dict, interval: str) -> dict:
    period_start = bucket["key_as_string"]
    if interval == "month":
        period_start = f"{period_start}-01"
    return {"period_start": period_start, "average_rating": round(bucket["average_rating"]["value"]), "games": bucket["doc_count"]}


def read_rating_history_items(aggregations: dict, parameters: dict) -> list:
    return [build_rating_point(bucket, parameters["interval"]) for bucket in aggregations["periods"]["buckets"]]


def build_length_item(group: str, games: int, average_ply_count: float) -> dict:
    return {"group": group, "games": games, "average_moves": round(average_ply_count / 2, 1)}


def build_game_length_body(parameters: dict) -> dict:
    filters = build_report_filters(parameters, [])
    average = {"avg": {"field": "ply_count"}}
    if parameters["group_by"] == "all":
        aggregations = {"games": {"value_count": {"field": "ply_count"}}, "average_ply_count": average}
        return build_report_body(filters, aggregations)
    groups = build_group_aggregation(parameters["group_by"], {"average_ply_count": average})
    return build_report_body(filters, {"groups": groups})


def build_group_length_item(bucket: dict) -> dict:
    return build_length_item(read_bucket_name(bucket), bucket["doc_count"], bucket["average_ply_count"]["value"])


def read_game_length_items(aggregations: dict, parameters: dict) -> list:
    if parameters["group_by"] != "all":
        return [build_group_length_item(bucket) for bucket in aggregations["groups"]["buckets"]]
    games = aggregations["games"]["value"]
    if games == 0:
        return []
    return [build_length_item("all", games, aggregations["average_ply_count"]["value"])]


def build_accuracy_body(parameters: dict) -> dict:
    filters = build_report_filters(parameters, ["player"]) + [{"exists": {"field": "accuracy"}}]
    groups = build_group_aggregation(parameters["group_by"], {"average_accuracy": {"avg": {"field": "accuracy"}}})
    return build_report_body(filters, {"groups": groups})


def build_accuracy_item(bucket: dict) -> dict:
    average_accuracy = round(bucket["average_accuracy"]["value"], 1)
    return {"group": read_bucket_name(bucket), "games": bucket["doc_count"], "average_accuracy": average_accuracy}


def read_accuracy_items(aggregations: dict, parameters: dict) -> list:
    return [build_accuracy_item(bucket) for bucket in aggregations["groups"]["buckets"]]


REPORT_BODY_BUILDERS = {
    "win_rate_by_opening": build_win_rate_body,
    "rating_history": build_rating_history_body,
    "game_length": build_game_length_body,
    "accuracy": build_accuracy_body,
}

REPORT_ITEM_READERS = {
    "win_rate_by_opening": read_win_rate_items,
    "rating_history": read_rating_history_items,
    "game_length": read_game_length_items,
    "accuracy": read_accuracy_items,
}


def choose_report_index(report_name: str, parameters: dict) -> str:
    if report_name == "game_length":
        return GAME_LENGTH_INDEXES[parameters["group_by"]]
    return "player_games"


def find_report(report_name: str, parameters: dict) -> dict:
    index_name = choose_report_index(report_name, parameters)
    body = REPORT_BODY_BUILDERS[report_name](parameters)
    with trace.measure_database_call("elasticsearch"):
        response = search_client.search(index=index_name, body=body)
    answer = dict(parameters)
    answer["items"] = REPORT_ITEM_READERS[report_name](response["aggregations"], parameters)
    return answer


def find_report_with_cache(report_name: str, parameters: dict, find_answer=find_report) -> dict:
    cache_key = f"cache:report:{report_name}:{build_parameters_hash(parameters)}"
    try:
        cached_answer = read_cached_answer(cache_key)
    except RedisError:
        return find_answer(report_name, parameters)
    trace.record_cache_result(cached_answer is not None)
    if cached_answer is not None:
        return cached_answer
    answer = find_answer(report_name, parameters)
    save_answer_to_cache(cache_key, answer, REPORT_CACHE_SECONDS)
    return answer


def get_win_rate_by_opening(player: str, dates: ReportDates) -> dict:
    parameters = build_report_parameters(dates, {"player": player, "min_games": MIN_OPENING_GAMES})
    return find_report_with_cache("win_rate_by_opening", parameters)


def get_rating_history(player: str, speed: str, interval: str, dates: ReportDates) -> dict:
    parameters = build_report_parameters(dates, {"player": player, "speed": speed, "interval": interval})
    return find_report_with_cache("rating_history", parameters)


def get_game_length(group_by: str, dates: ReportDates) -> dict:
    parameters = build_report_parameters(dates, {"group_by": group_by})
    return find_report_with_cache("game_length", parameters)


def get_accuracy(player: str | None, group_by: str, dates: ReportDates) -> dict:
    parameters = build_report_parameters(dates, {"player": player, "group_by": group_by})
    return find_report_with_cache("accuracy", parameters)
