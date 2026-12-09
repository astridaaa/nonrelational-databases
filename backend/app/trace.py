import time
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from fastapi import Request, Response

current_trace: ContextVar[dict | None] = ContextVar("current_trace", default=None)


def start_trace() -> dict:
    trace = {"database_calls": {}, "cache_result": None}
    current_trace.set(trace)
    return trace


def record_database_call(database_name: str, milliseconds: int) -> None:
    trace = current_trace.get()
    if trace is None:
        return
    database_calls = trace["database_calls"]
    database_calls[database_name] = database_calls.get(database_name, 0) + milliseconds


def record_cache_result(is_hit: bool) -> None:
    trace = current_trace.get()
    if trace is None:
        return
    if is_hit:
        trace["cache_result"] = "HIT"
    else:
        trace["cache_result"] = "MISS"


def build_database_trace_text(database_calls: dict) -> str:
    parts = []
    for database_name, milliseconds in database_calls.items():
        parts.append(f"{database_name}={milliseconds}ms")
    return "; ".join(parts)


def get_elapsed_milliseconds(start_time: float) -> int:
    return round((time.perf_counter() - start_time) * 1000)


@contextmanager
def measure_database_call(database_name: str) -> Iterator[None]:
    start_time = time.perf_counter()
    try:
        yield
    finally:
        record_database_call(database_name, get_elapsed_milliseconds(start_time))


async def add_trace_headers(request: Request, call_next) -> Response:
    trace = start_trace()
    start_time = time.perf_counter()
    response = await call_next(request)
    elapsed_milliseconds = get_elapsed_milliseconds(start_time)
    response.headers["X-DB-Trace"] = build_database_trace_text(trace["database_calls"])
    if trace["cache_result"] is not None:
        response.headers["X-Cache"] = trace["cache_result"]
    response.headers["X-Response-Time-Ms"] = str(elapsed_milliseconds)
    return response
