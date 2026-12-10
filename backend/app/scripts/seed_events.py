import random
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone

import chess

from app.db.mongo_client import database
from app.db.neo4j_client import run_neo4j_query
from app.db.search_client import create_search_indexes, index_admin_client
from app.importer.game_saver import send_to_search
from app.scripts import demo_data
from app.scripts.seed_demo import build_users_in_order, find_demo_club_documents, find_demo_users
from app.services.event_service import EVENTS_INDEX, build_event, find_age_group

RANDOM_SEED = 2026
EVENT_BATCH_SIZE = 1000
EVENT_ID_PREFIX = "demo_event_"
RESET_ARGUMENT = "--reset"
LOWEST_ACTIVE_DAY_CHANCE = 0.15
HIGHEST_ACTIVE_DAY_CHANCE = 0.6
MOST_GAME_VIEWS_PER_DAY = 4
MOST_SEARCHES_PER_DAY = 2
MOST_EXPLORES_PER_DAY = 5
SECONDS_PER_DAY = 86400
OPENING_FIRST_MOVES = ["e4", "d4", "c4", "Nf3"]

FIND_DEMO_FRIENDSHIPS_QUERY = """
UNWIND $user_ids AS user_id
MATCH (sender:User {id: user_id})-[friendship:FRIEND]->(receiver:User)
WHERE receiver.id IN $user_ids
RETURN sender.id AS sender_id, receiver.id AS receiver_id, friendship.since.epochMillis AS since
ORDER BY sender_id, receiver_id
"""


def build_position_keys() -> list:
    position_keys = [chess.Board().epd()]
    for san in OPENING_FIRST_MOVES:
        board = chess.Board()
        board.push_san(san)
        position_keys.append(board.epd())
    return position_keys


def build_user_event(users: dict, event_type: str, user_id: str, target_type: str | None, target_id: str | None, time: datetime) -> dict:
    age_group = find_age_group(users[user_id]["birth_year"], time.year)
    return build_event(event_type, user_id, age_group, target_type, target_id, time)


def build_register_events(users: dict) -> list:
    events = []
    for user_id, user in users.items():
        events.append(build_user_event(users, "register", user_id, "user", user_id, user["created_at"]))
    return events


def build_note_events(users: dict) -> list:
    found = database.notes.find({"author_id": {"$in": list(users)}}, {"author_id": True, "created_at": True})
    events = []
    for note in found:
        events.append(build_user_event(users, "note_create", note["author_id"], "note", str(note["_id"]), note["created_at"]))
    return events


def build_comment_events(users: dict) -> list:
    fields = {"_id": False, "note_id": True, "author_id": True, "created_at": True}
    events = []
    for comment in database.comments.find({"author_id": {"$in": list(users)}}, fields):
        events.append(build_user_event(users, "comment_create", comment["author_id"], "note", comment["note_id"], comment["created_at"]))
    return events


def build_like_events(users: dict) -> list:
    fields = {"_id": False, "note_id": True, "user_id": True, "created_at": True}
    events = []
    for like in database.likes.find({"user_id": {"$in": list(users)}}, fields):
        events.append(build_user_event(users, "like", like["user_id"], "note", like["note_id"], like["created_at"]))
    return events


def build_friend_events(users: dict) -> list:
    events = []
    for row in run_neo4j_query(FIND_DEMO_FRIENDSHIPS_QUERY, {"user_ids": list(users)}):
        since = datetime.fromtimestamp(row["since"] / 1000, timezone.utc)
        events.append(build_user_event(users, "friend_accept", row["receiver_id"], "user", row["sender_id"], since))
    return events


def build_club_events(users: dict) -> list:
    users_by_name = {user["username"]: user for user in users.values()}
    events = []
    for club in find_demo_club_documents(users_by_name).values():
        events.append(build_user_event(users, "club_create", club["owner_id"], "club", str(club["_id"]), club["created_at"]))
    return events


def choose_day_actions(generator: random.Random, game_ids: list, position_keys: list, user_id: str) -> list:
    actions = [("login", "user", user_id)]
    for number in range(generator.randint(0, MOST_GAME_VIEWS_PER_DAY)):
        actions.append(("game_view", "game", generator.choice(game_ids)))
    for number in range(generator.randint(0, MOST_SEARCHES_PER_DAY)):
        actions.append(("search", None, None))
    for number in range(generator.randint(0, MOST_EXPLORES_PER_DAY)):
        actions.append(("opening_explore", "position", generator.choice(position_keys)))
    return actions


def build_day_events(users: dict, user_id: str, day: datetime, actions: list, generator: random.Random) -> list:
    events = []
    for event_type, target_type, target_id in actions:
        time = day + timedelta(seconds=generator.randrange(SECONDS_PER_DAY))
        events.append(build_user_event(users, event_type, user_id, target_type, target_id, time))
    return events


def build_one_user_events(users: dict, user_id: str, today: datetime, generator: random.Random) -> list:
    game_ids = [game["id"] for game in demo_data.GAMES]
    position_keys = build_position_keys()
    active_day_chance = generator.uniform(LOWEST_ACTIVE_DAY_CHANCE, HIGHEST_ACTIVE_DAY_CHANCE)
    registered_days_ago = (today.date() - users[user_id]["created_at"].date()).days
    events = []
    for days_ago in range(registered_days_ago - 1, 0, -1):
        if generator.random() > active_day_chance:
            continue
        actions = choose_day_actions(generator, game_ids, position_keys, user_id)
        events.extend(build_day_events(users, user_id, today - timedelta(days=days_ago), actions, generator))
    return events


def build_activity_events(users: dict) -> list:
    generator = random.Random(RANDOM_SEED)
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    events = []
    for user_id in users:
        events.extend(build_one_user_events(users, user_id, today, generator))
    return events


EVENT_BUILDERS = [
    build_register_events,
    build_note_events,
    build_comment_events,
    build_like_events,
    build_friend_events,
    build_club_events,
    build_activity_events,
]


def build_all_events(users: dict) -> list:
    events = []
    for build_events in EVENT_BUILDERS:
        events.extend(build_events(users))
    return events


def save_events(events: list) -> None:
    actions = []
    for number, event in enumerate(events):
        actions.append({"_index": EVENTS_INDEX, "_id": f"{EVENT_ID_PREFIX}{number:06d}", "_source": event})
    for start in range(0, len(actions), EVENT_BATCH_SIZE):
        send_to_search(actions[start:start + EVENT_BATCH_SIZE])
    index_admin_client.indices.refresh(index=EVENTS_INDEX)


def has_seeded_events(user_ids: list) -> bool:
    filters = [{"terms": {"user_id": user_ids}}, {"term": {"type": "register"}}]
    return index_admin_client.count(index=EVENTS_INDEX, query={"bool": {"filter": filters}})["count"] > 0


def delete_demo_events(user_ids: list) -> int:
    query = {"terms": {"user_id": user_ids}}
    response = index_admin_client.delete_by_query(index=EVENTS_INDEX, query=query, refresh=True, conflicts="proceed")
    return response["deleted"]


def read_demo_users() -> dict:
    users = find_demo_users()
    if len(users) < len(demo_data.USERS):
        raise SystemExit("Stopped: demo users are missing, run app.scripts.seed_demo first")
    return build_users_in_order(users)


def seed_events(is_reset: bool) -> None:
    create_search_indexes()
    users = read_demo_users()
    if is_reset:
        print(f"Deleted {delete_demo_events(list(users))} events of demo users")
    if has_seeded_events(list(users)):
        print("Demo events already exist, nothing was added. Use --reset to create them again.")
        return
    events = build_all_events(users)
    save_events(events)
    print(f"Added {len(events)} events")
    for event_type, count in sorted(Counter(event["type"] for event in events).items()):
        print(f"  {event_type}: {count}")


if __name__ == "__main__":
    seed_events(RESET_ARGUMENT in sys.argv[1:])
