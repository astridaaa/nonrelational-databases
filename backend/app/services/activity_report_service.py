from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException

from app import trace
from app.db.mongo_client import database
from app.db.neo4j_client import run_neo4j_query
from app.db.search_client import search_client
from app.services.event_service import AGE_GROUP_NAMES, EVENTS_INDEX
from app.services.report_service import build_report_body, find_report_with_cache

DEFAULT_PERIOD_DAYS = 60
WRITER_LIMIT = 10000
AVERAGE_DECIMALS = 2
METRIC_EVENT_TYPES = {"registrations": "register", "notes": "note_create", "game_views": "game_view"}
WRITER_EVENT_TYPES = ["note_create", "comment_create"]
HAS_USER_FILTER = {"exists": {"field": "user_id"}}

COUNT_USERS_QUERY = "MATCH (user:User) RETURN count(user) AS users"
COUNT_FRIENDSHIPS_QUERY = "MATCH ()-[friendship:FRIEND]->() RETURN count(friendship) AS friendships"


def build_period(date_from: date | None, date_to: date | None) -> dict:
    last_day = date_to or datetime.now(timezone.utc).date()
    first_day = date_from or last_day - timedelta(days=DEFAULT_PERIOD_DAYS - 1)
    if first_day > last_day:
        raise HTTPException(status_code=400, detail="date_from must not be after date_to")
    return {"date_from": first_day.isoformat(), "date_to": last_day.isoformat()}


def build_time_filter(parameters: dict) -> dict:
    return {"range": {"time": {"gte": parameters["date_from"], "lte": f"{parameters['date_to']}||/d"}}}


def search_events(filters: list, aggregations: dict) -> dict:
    body = build_report_body(filters, aggregations)
    with trace.measure_database_call("elasticsearch"):
        response = search_client.search(index=EVENTS_INDEX, body=body)
    return response["aggregations"]


def find_activity(report_name: str, parameters: dict) -> dict:
    filters = [{"term": {"type": METRIC_EVENT_TYPES[parameters["metric"]]}}, build_time_filter(parameters)]
    histogram = {
        "field": "time",
        "calendar_interval": parameters["interval"],
        "format": "yyyy-MM-dd",
        "min_doc_count": 0,
        "extended_bounds": {"min": parameters["date_from"], "max": parameters["date_to"]},
    }
    aggregations = search_events(filters, {"periods": {"date_histogram": histogram}})
    answer = dict(parameters)
    answer["items"] = []
    for bucket in aggregations["periods"]["buckets"]:
        answer["items"].append({"period_start": bucket["key_as_string"], "count": bucket["doc_count"]})
    return answer


def find_writer_ids(parameters: dict) -> list:
    filters = [{"terms": {"type": WRITER_EVENT_TYPES}}, build_time_filter(parameters), HAS_USER_FILTER]
    aggregations = search_events(filters, {"writers": {"terms": {"field": "user_id", "size": WRITER_LIMIT}}})
    return [bucket["key"] for bucket in aggregations["writers"]["buckets"]]


def build_group_filters(parameters: dict) -> dict:
    if parameters["group_by"] == "age":
        return {name: {"term": {"age_group": name}} for name in AGE_GROUP_NAMES}
    is_writer = {"terms": {"user_id": find_writer_ids(parameters)}}
    return {"writers": is_writer, "others": {"bool": {"must_not": is_writer}}}


def build_group_aggregations(group_filters: dict) -> dict:
    users = {"cardinality": {"field": "user_id"}}
    histogram = {"field": "time", "calendar_interval": "day", "min_doc_count": 1}
    measures = {
        "users": users,
        "days": {"date_histogram": histogram, "aggs": {"users": users}},
        "active_user_days": {"sum_bucket": {"buckets_path": "days>users"}},
    }
    return {"groups": {"filters": {"filters": group_filters}, "aggs": measures}}


def build_group_item(group: str, bucket: dict) -> dict:
    actions = bucket["doc_count"]
    active_user_days = int(bucket["active_user_days"]["value"] or 0)
    average = 0
    if active_user_days:
        average = round(actions / active_user_days, AVERAGE_DECIMALS)
    return {
        "group": group,
        "users": bucket["users"]["value"],
        "actions": actions,
        "active_user_days": active_user_days,
        "actions_per_active_user_per_day": average,
    }


def find_activity_by_group(report_name: str, parameters: dict) -> dict:
    group_filters = build_group_filters(parameters)
    filters = [build_time_filter(parameters), HAS_USER_FILTER]
    aggregations = search_events(filters, build_group_aggregations(group_filters))
    buckets = aggregations["groups"]["buckets"]
    answer = dict(parameters)
    answer["items"] = [build_group_item(group, buckets[group]) for group in group_filters]
    return answer


def count_mongo_documents() -> dict:
    with trace.measure_database_call("mongo"):
        return {
            "notes": database.notes.estimated_document_count(),
            "comments": database.comments.estimated_document_count(),
            "likes": database.likes.estimated_document_count(),
        }


def divide_for_average(total: int, count: int) -> float:
    if count == 0:
        return 0
    return round(total / count, AVERAGE_DECIMALS)


def find_community_averages(report_name: str, parameters: dict) -> dict:
    answer = count_mongo_documents()
    answer["users"] = run_neo4j_query(COUNT_USERS_QUERY, {})[0]["users"]
    answer["friendships"] = run_neo4j_query(COUNT_FRIENDSHIPS_QUERY, {})[0]["friendships"]
    answer["comments_per_note"] = divide_for_average(answer["comments"], answer["notes"])
    answer["likes_per_note"] = divide_for_average(answer["likes"], answer["notes"])
    answer["friends_per_user"] = divide_for_average(2 * answer["friendships"], answer["users"])
    return answer


def get_activity(metric: str, interval: str, date_from: date | None, date_to: date | None) -> dict:
    parameters = build_period(date_from, date_to)
    parameters.update({"metric": metric, "interval": interval})
    return find_report_with_cache("activity", parameters, find_activity)


def get_community_averages() -> dict:
    return find_report_with_cache("community_averages", {}, find_community_averages)


def get_activity_by_group(group_by: str, date_from: date | None, date_to: date | None) -> dict:
    parameters = build_period(date_from, date_to)
    parameters["group_by"] = group_by
    return find_report_with_cache("activity_by_group", parameters, find_activity_by_group)
