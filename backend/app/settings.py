import os

APP_TITLE = "ChessGraph API"
APP_VERSION = "0.1.0"
API_PREFIX = "/api/v1"

FRONTEND_ORIGIN = os.environ.get("FRONTEND_ORIGIN", "http://localhost:5173")
TRACE_HEADER_NAMES = ["X-DB-Trace", "X-Cache", "X-Response-Time-Ms"]

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100
