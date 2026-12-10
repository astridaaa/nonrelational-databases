from elasticsearch import BadRequestError, Elasticsearch

from app import settings

SEARCH_TIMEOUT_SECONDS = 5
INDEX_ADMIN_TIMEOUT_SECONDS = 60
SEARCH_RETRY_COUNT = 0
SUGGESTION_MIN_LETTERS = 2
SUGGESTION_MAX_LETTERS = 20

search_client = Elasticsearch(
    settings.ELASTICSEARCH_URL,
    request_timeout=SEARCH_TIMEOUT_SECONDS,
    max_retries=SEARCH_RETRY_COUNT,
)
index_admin_client = search_client.options(request_timeout=INDEX_ADMIN_TIMEOUT_SECONDS)

INDEX_SETTINGS = {
    "number_of_shards": 1,
    "number_of_replicas": 0,
    "analysis": {
        "tokenizer": {
            "suggestion_tokenizer": {
                "type": "edge_ngram",
                "min_gram": SUGGESTION_MIN_LETTERS,
                "max_gram": SUGGESTION_MAX_LETTERS,
                "token_chars": ["letter", "digit"],
            },
            "word_tokenizer": {"type": "pattern", "pattern": "[^\\p{L}\\p{Nd}]+"},
        },
        "analyzer": {
            "suggestion_analyzer": {"type": "custom", "tokenizer": "suggestion_tokenizer", "filter": ["lowercase"]},
            "word_analyzer": {"type": "custom", "tokenizer": "word_tokenizer", "filter": ["lowercase"]},
            "moves_analyzer": {"type": "custom", "tokenizer": "whitespace", "filter": ["lowercase"]},
        },
    },
}

KEYWORD = {"type": "keyword"}
INTEGER = {"type": "integer"}
FLOAT = {"type": "float"}
DATE = {"type": "date"}
PLAIN_TEXT = {"type": "text"}
MOVES_TEXT = {"type": "text", "analyzer": "moves_analyzer"}

NAME_TEXT = {
    "type": "text",
    "analyzer": "word_analyzer",
    "fields": {
        "keyword": KEYWORD,
        "suggest": {
            "type": "text",
            "analyzer": "suggestion_analyzer",
            "search_analyzer": "word_analyzer",
        },
    },
}

RATINGS = {
    "properties": {
        "bullet": INTEGER,
        "blitz": INTEGER,
        "rapid": INTEGER,
        "classical": INTEGER,
    }
}

GAMES_FIELDS = {
    "database_id": KEYWORD,
    "white": NAME_TEXT,
    "black": NAME_TEXT,
    "white_rating": INTEGER,
    "black_rating": INTEGER,
    "result": KEYWORD,
    "eco_code": KEYWORD,
    "opening_name": NAME_TEXT,
    "speed": KEYWORD,
    "played_at": DATE,
    "ply_count": INTEGER,
    "moves": MOVES_TEXT,
}

PLAYER_GAMES_FIELDS = {
    "database_id": KEYWORD,
    "game_id": KEYWORD,
    "player": KEYWORD,
    "color": KEYWORD,
    "opponent": KEYWORD,
    "outcome": KEYWORD,
    "opening_name": NAME_TEXT,
    "eco_code": KEYWORD,
    "rating": INTEGER,
    "ply_count": INTEGER,
    "accuracy": FLOAT,
    "speed": KEYWORD,
    "played_at": DATE,
}

PLAYERS_FIELDS = {
    "username": NAME_TEXT,
    "ratings": RATINGS,
    "games_count": INTEGER,
}

USERS_FIELDS = {
    "username": NAME_TEXT,
    "display_name": NAME_TEXT,
}

CLUBS_FIELDS = {
    "name": NAME_TEXT,
    "description": PLAIN_TEXT,
}

NOTES_FIELDS = {
    "text": PLAIN_TEXT,
    "game_id": KEYWORD,
    "author_username": NAME_TEXT,
    "created_at": DATE,
}

EVENTS_FIELDS = {
    "time": DATE,
    "type": KEYWORD,
    "user_id": KEYWORD,
    "age_group": KEYWORD,
    "target_type": KEYWORD,
    "target_id": KEYWORD,
}

INDEX_FIELDS = {
    "games": GAMES_FIELDS,
    "player_games": PLAYER_GAMES_FIELDS,
    "players": PLAYERS_FIELDS,
    "users": USERS_FIELDS,
    "clubs": CLUBS_FIELDS,
    "notes": NOTES_FIELDS,
    "events": EVENTS_FIELDS,
}


def create_search_index(index_name: str, fields: dict) -> None:
    mappings = {"dynamic": "strict", "properties": fields}
    try:
        index_admin_client.indices.create(index=index_name, settings=INDEX_SETTINGS, mappings=mappings)
    except BadRequestError as error:
        if error.error != "resource_already_exists_exception":
            raise


def create_search_indexes() -> list[str]:
    created_names = []
    for index_name, fields in INDEX_FIELDS.items():
        if index_admin_client.indices.exists(index=index_name):
            continue
        create_search_index(index_name, fields)
        created_names.append(index_name)
    return created_names
