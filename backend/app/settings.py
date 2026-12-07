import os

APP_TITLE = "ChessGraph API"
APP_VERSION = "0.1.0"
API_PREFIX = "/api/v1"

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://mongo:27017")
NEO4J_URL = os.environ.get("NEO4J_URL", "bolt://neo4j:7687")
NEO4J_USER = os.environ.get("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD", "")
REDIS_URL = os.environ.get("REDIS_URL", "redis://redis:6379/0")
ELASTICSEARCH_URL = os.environ.get("ELASTICSEARCH_URL", "http://elasticsearch:9200")
STOCKFISH_PATH = os.environ.get("STOCKFISH_PATH", "/usr/games/stockfish")
FRONTEND_ORIGIN = os.environ.get("FRONTEND_ORIGIN", "http://localhost:5173")
IMPORT_GAME_LIMIT = int(os.environ.get("IMPORT_GAME_LIMIT", "5000"))

TRACE_HEADER_NAMES = ["X-DB-Trace", "X-Cache", "X-Response-Time-Ms"]

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100
