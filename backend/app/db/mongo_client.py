from pymongo import ASCENDING, MongoClient

from app import settings

DATABASE_NAME = "chessgraph"
MONGO_TIMEOUT_MILLISECONDS = 2000

mongo_client = MongoClient(settings.MONGO_URL, serverSelectionTimeoutMS=MONGO_TIMEOUT_MILLISECONDS)
database = mongo_client[DATABASE_NAME]


def create_mongo_indexes() -> None:
    database.users.create_index("username", unique=True)
    database.users.create_index("email", unique=True)

    database.games.create_index([("database_id", ASCENDING), ("played_at", ASCENDING)])
    database.games.create_index("eco_code")
    database.games.create_index("white.username")
    database.games.create_index("black.username")
    database.games.create_index("speed")

    database.notes.create_index("game_id")
    database.notes.create_index("author_id")

    database.comments.create_index([("note_id", ASCENDING), ("created_at", ASCENDING)])

    database.likes.create_index([("note_id", ASCENDING), ("user_id", ASCENDING)], unique=True)
