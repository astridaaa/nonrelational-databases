import re
import sys
import time
from datetime import datetime, timedelta, timezone

import chess
from bson import ObjectId
from pymongo import UpdateOne

from app.db.mongo_client import database, get_time_as_stored_in_mongo
from app.db.neo4j_client import create_neo4j_constraints, run_neo4j_query
from app.db.redis_client import redis_client
from app.importer.game_parsing import build_position_keys_from_moves
from app.importer.game_saver import delete_database_caches
from app.models.common import SPEED_NAMES
from app.scripts import demo_data
from app.services.account_service import build_public_user, build_user_from_document, hash_password
from app.services.club_service import build_leaderboard_cache_key
from app.services.game_service import TRENDING_SECONDS, build_trending_key, get_today_in_utc
from app.services.leaderboard_service import fill_rating_leaderboards
from app.services.note_service import build_note, build_note_for_search
from app.services.search_index_service import (
    index_club,
    index_note,
    index_user,
    remove_club_from_search,
    remove_note_from_search,
)

OLDEST_USER_DAYS = 59
HOURS_BETWEEN_USERS = 28
MICROSECONDS_PER_MILLISECOND = 1000
GENERATED_NOTE_COUNT = 56
REDIS_SCAN_COUNT = 500
DEMO_GAME_PREFIX = "demo_game_"
DEMO_PLAYER_PREFIX = "demo_player_"
RESET_ARGUMENT = "--reset"

SAVE_USER_NODES_QUERY = """
UNWIND $rows AS row
MERGE (user:User {id: row.user_id})
SET user.username = row.username
"""

SAVE_PLAYER_NODES_QUERY = """
UNWIND $usernames AS username
MERGE (:Player {username: username})
"""

LINK_USERS_TO_PLAYERS_QUERY = """
UNWIND $rows AS row
MATCH (user:User {id: row.user_id})
OPTIONAL MATCH (user)-[old_link:PLAYS_AS]->(:Player)
DELETE old_link
WITH DISTINCT user, row
MATCH (player:Player {username: row.player_username})
MERGE (user)-[:PLAYS_AS]->(player)
"""

SAVE_FRIENDSHIPS_QUERY = """
UNWIND $rows AS row
MATCH (first:User {id: row.first_id}), (second:User {id: row.second_id})
MERGE (first)-[friendship:FRIEND]-(second)
ON CREATE SET friendship.since = row.since
"""

SAVE_FRIEND_REQUESTS_QUERY = """
UNWIND $rows AS row
MATCH (sender:User {id: row.sender_id}), (receiver:User {id: row.receiver_id})
WHERE NOT (sender)-[:FRIEND]-(receiver) AND NOT (receiver)-[:FRIEND_REQUEST]->(sender)
MERGE (sender)-[:FRIEND_REQUEST]->(receiver)
"""

FIND_FRIENDS_QUERY = """
UNWIND $user_ids AS user_id
MATCH (user:User {id: user_id})-[:FRIEND]-(friend:User)
RETURN user.id AS user_id, friend.id AS friend_id
"""

FIND_DEMO_CLUBS_QUERY = """
UNWIND $owner_ids AS owner_id
MATCH (owner:User {id: owner_id})-[:MEMBER_OF {role: 'owner'}]->(club:Club)
RETURN club.id AS club_id, club.name AS name, owner.id AS owner_id
"""

CREATE_CLUB_NODES_QUERY = """
UNWIND $rows AS row
MATCH (owner:User {id: row.owner_id})
MERGE (club:Club {id: row.club_id})
SET club.name = row.name, club.visibility = row.visibility
MERGE (owner)-[membership:MEMBER_OF]->(club)
ON CREATE SET membership.role = 'owner', membership.since = row.created_at
"""

SAVE_MEMBERSHIPS_QUERY = """
UNWIND $rows AS row
MATCH (user:User {id: row.user_id}), (club:Club {id: row.club_id})
MERGE (user)-[membership:MEMBER_OF]->(club)
ON CREATE SET membership.role = row.role, membership.since = row.since
"""

SAVE_JOIN_REQUESTS_QUERY = """
UNWIND $rows AS row
MATCH (user:User {id: row.user_id}), (club:Club {id: row.club_id})
WHERE NOT (user)-[:MEMBER_OF]->(club) AND NOT (user)-[:INVITED]->(club)
MERGE (user)-[:JOIN_REQUEST]->(club)
"""

SAVE_INVITATIONS_QUERY = """
UNWIND $rows AS row
MATCH (user:User {id: row.user_id}), (club:Club {id: row.club_id})
WHERE NOT (user)-[:MEMBER_OF]->(club) AND NOT (user)-[:JOIN_REQUEST]->(club)
MERGE (user)-[:INVITED]->(club)
"""

COUNT_GRAPH_QUERY = """
UNWIND $user_ids AS user_id
MATCH (user:User {id: user_id})
RETURN sum(COUNT { (user)-[:FRIEND]->() }) AS friendships,
       sum(COUNT { (user)-[:FRIEND_REQUEST]->() }) AS friend_requests,
       sum(COUNT { (user)-[:MEMBER_OF]->() }) AS club_memberships,
       sum(COUNT { (user)-[:JOIN_REQUEST]->() }) AS join_requests,
       sum(COUNT { (user)-[:INVITED]->() }) AS invitations,
       sum(COUNT { (user)-[:PLAYS_AS]->() }) AS player_links
"""

DELETE_USER_NODES_QUERY = """
UNWIND $user_ids AS user_id
MATCH (user:User {id: user_id})
DETACH DELETE user
"""

DELETE_CLUB_NODES_QUERY = """
UNWIND $club_ids AS club_id
MATCH (club:Club {id: club_id})
DETACH DELETE club
"""

DELETE_PLAYER_NODES_QUERY = """
UNWIND $usernames AS username
MATCH (player:Player {username: username})
DETACH DELETE player
"""


def cut_to_milliseconds(moment: datetime) -> datetime:
    whole_milliseconds = moment.microsecond // MICROSECONDS_PER_MILLISECOND * MICROSECONDS_PER_MILLISECOND
    return moment.replace(microsecond=whole_milliseconds)


def build_fraction(number: int) -> float:
    return (number * 37 % 90 + 5) / 100


def pick_time_between(start: datetime, end: datetime, number: int) -> datetime:
    return cut_to_milliseconds(start + (end - start) * build_fraction(number))


def build_demo_email(username: str) -> str:
    return f"{username}@{demo_data.DEMO_EMAIL_DOMAIN}"


def is_demo_email(email: str) -> bool:
    return email.endswith("@" + demo_data.DEMO_EMAIL_DOMAIN)


def check_is_demo_user(document: dict) -> None:
    if not is_demo_email(document["email"]):
        raise ValueError(f"{document['username']} has no demo email, so it would not be demo data")


def find_demo_user_documents() -> list:
    email_pattern = re.escape("@" + demo_data.DEMO_EMAIL_DOMAIN) + "$"
    return list(database.users.find({"email": {"$regex": email_pattern}}, {"password_hash": False}))


def find_demo_users() -> dict:
    users = {}
    for document in find_demo_user_documents():
        user = build_user_from_document(document)
        users[user["username"]] = user
    return users


def check_usernames_are_free() -> None:
    usernames = [row[0] for row in demo_data.USERS]
    documents = database.users.find({"username": {"$in": usernames}}, {"username": True, "email": True})
    taken = [document["username"] for document in documents if not is_demo_email(document["email"])]
    if taken:
        raise SystemExit(f"Stopped: these usernames belong to users that are not demo users: {', '.join(taken)}")


def build_user_document(index: int, row: tuple, password_hash: str, now: datetime) -> dict:
    username, display_name, birth_year, country, comment_policy = row
    created_at = now - timedelta(days=OLDEST_USER_DAYS) + timedelta(hours=index * HOURS_BETWEEN_USERS)
    document = {
        "username": username,
        "email": build_demo_email(username),
        "password_hash": password_hash,
        "display_name": display_name,
        "birth_year": birth_year,
        "country": country,
        "player_username": demo_data.PLAYER_LINKS.get(username),
        "default_comment_policy": comment_policy,
        "created_at": cut_to_milliseconds(created_at),
    }
    check_is_demo_user(document)
    return document


def insert_missing_users(now: datetime) -> int:
    existing_usernames = set(find_demo_users())
    missing = [(index, row) for index, row in enumerate(demo_data.USERS) if row[0] not in existing_usernames]
    if not missing:
        return 0
    password_hash = hash_password(demo_data.DEMO_PASSWORD)
    documents = [build_user_document(index, row, password_hash, now) for index, row in missing]
    database.users.insert_many(documents)
    return len(documents)


def save_user_nodes(users: dict) -> None:
    rows = [{"user_id": user["id"], "username": user["username"]} for user in users.values()]
    run_neo4j_query(SAVE_USER_NODES_QUERY, {"rows": rows})


def link_users_to_players(users: dict) -> None:
    rows = []
    for user in users.values():
        if user["player_username"]:
            rows.append({"user_id": user["id"], "player_username": user["player_username"]})
    run_neo4j_query(LINK_USERS_TO_PLAYERS_QUERY, {"rows": rows})


def index_users(users: dict) -> None:
    for user in users.values():
        index_user(build_public_user(user))


def insert_missing_players() -> int:
    player_ids = [row[0] for row in demo_data.PLAYERS]
    found = database.players.find({"_id": {"$in": player_ids}}, {"_id": True})
    existing_ids = {document["_id"] for document in found}
    documents = []
    for player_id, ratings, games_count in demo_data.PLAYERS:
        if player_id not in existing_ids:
            documents.append({"_id": player_id, "ratings": ratings, "games_count": games_count})
    if documents:
        database.players.insert_many(documents)
    return len(documents)


def save_player_nodes() -> None:
    usernames = [row[0] for row in demo_data.PLAYERS]
    run_neo4j_query(SAVE_PLAYER_NODES_QUERY, {"usernames": usernames})


def find_game_problem(game: dict, moves: list) -> str | None:
    board = chess.Board()
    for ply, san in enumerate(moves, start=1):
        try:
            board.push_san(san)
        except ValueError:
            return f"illegal move {san} at half-move {ply}"
    if board.is_checkmate() and board.result() != game["result"]:
        return f"the final checkmate gives {board.result()}, not {game['result']}"
    return None


def build_game_player(name: str) -> dict:
    return {"username": name, "rating": None, "rating_change": None}


def build_game_document(game: dict, moves: list) -> dict:
    year, month, day = game["played_at"]
    return {
        "_id": game["id"],
        "database_id": demo_data.DEMO_DATABASE_ID,
        "white": build_game_player(game["white"]),
        "black": build_game_player(game["black"]),
        "result": game["result"],
        "termination": None,
        "time_control": None,
        "speed": None,
        "played_at": datetime(year, month, day, tzinfo=timezone.utc),
        "eco_code": game["eco_code"],
        "opening_name": game["opening_name"],
        "moves": moves,
        "ply_count": len(moves),
        "position_keys": build_position_keys_from_moves(moves),
        "evaluations": [],
        "accuracy": None,
        "view_count": 0,
    }


def build_valid_game_documents() -> tuple[list, list]:
    documents = []
    skipped = []
    for game in demo_data.GAMES:
        moves = game["moves"].split()
        problem = find_game_problem(game, moves)
        if problem:
            skipped.append(f"{game['id']}: {problem}")
            continue
        documents.append(build_game_document(game, moves))
    return documents, skipped


def insert_missing_games() -> list:
    documents, skipped = build_valid_game_documents()
    game_ids = [document["_id"] for document in documents]
    found = database.games.find({"_id": {"$in": game_ids}}, {"_id": True})
    existing_ids = {document["_id"] for document in found}
    missing = [document for document in documents if document["_id"] not in existing_ids]
    if missing:
        database.games.insert_many(missing)
        delete_database_caches(demo_data.DEMO_DATABASE_ID)
    return skipped


def find_demo_games() -> dict:
    found = database.games.find({"database_id": demo_data.DEMO_DATABASE_ID}, {"ply_count": True})
    return {document["_id"]: document["ply_count"] for document in found}


def save_game_database(users: dict, now: datetime) -> None:
    owner = users[demo_data.DEMO_DATABASE_OWNER]
    games_count = database.games.count_documents({"database_id": demo_data.DEMO_DATABASE_ID})
    new_database = {
        "name": demo_data.DEMO_DATABASE_NAME,
        "source": "upload",
        "owner_id": owner["id"],
        "created_at": pick_time_between(owner["created_at"], now, 1),
    }
    database.game_databases.update_one(
        {"_id": demo_data.DEMO_DATABASE_ID},
        {"$set": {"games_count": games_count, "status": "ready"}, "$setOnInsert": new_database},
        upsert=True,
    )


def build_friend_pairs() -> list:
    pairs = []
    for group in demo_data.FRIEND_GROUPS:
        for index, username in enumerate(group):
            pairs.append((username, group[(index + 1) % len(group)]))
            pairs.append((username, group[(index + 2) % len(group)]))
    pairs.extend(demo_data.EXTRA_FRIENDSHIPS)
    return pairs


def save_friendships(users: dict, now: datetime) -> None:
    rows = []
    for number, (first_name, second_name) in enumerate(build_friend_pairs()):
        first = users[first_name]
        second = users[second_name]
        later_created_at = max(first["created_at"], second["created_at"])
        since = pick_time_between(later_created_at, now, number)
        rows.append({"first_id": first["id"], "second_id": second["id"], "since": since})
    run_neo4j_query(SAVE_FRIENDSHIPS_QUERY, {"rows": rows})


def save_friend_requests(users: dict) -> None:
    rows = []
    for sender_name, receiver_name in demo_data.FRIEND_REQUESTS:
        rows.append({"sender_id": users[sender_name]["id"], "receiver_id": users[receiver_name]["id"]})
    run_neo4j_query(SAVE_FRIEND_REQUESTS_QUERY, {"rows": rows})


def find_demo_clubs(users: dict) -> list:
    owner_ids = [user["id"] for user in users.values()]
    return run_neo4j_query(FIND_DEMO_CLUBS_QUERY, {"owner_ids": owner_ids})


def build_club_document(number: int, club: dict, users: dict, now: datetime) -> dict:
    owner = users[club["owner"]]
    return {
        "_id": ObjectId(),
        "name": club["name"],
        "description": club["description"],
        "visibility": club["visibility"],
        "owner_id": owner["id"],
        "created_at": pick_time_between(owner["created_at"], now, number),
    }


def build_club_node_row(document: dict) -> dict:
    return {
        "club_id": str(document["_id"]),
        "owner_id": document["owner_id"],
        "name": document["name"],
        "visibility": document["visibility"],
        "created_at": document["created_at"],
    }


def insert_missing_clubs(users: dict, now: datetime) -> None:
    existing = {(row["name"], row["owner_id"]) for row in find_demo_clubs(users)}
    documents = []
    for number, club in enumerate(demo_data.CLUBS):
        if (club["name"], users[club["owner"]]["id"]) not in existing:
            documents.append(build_club_document(number, club, users, now))
    if not documents:
        return None
    database.clubs.insert_many(documents)
    rows = [build_club_node_row(document) for document in documents]
    run_neo4j_query(CREATE_CLUB_NODES_QUERY, {"rows": rows})


def find_demo_club_documents(users: dict) -> dict:
    club_ids = [ObjectId(row["club_id"]) for row in find_demo_clubs(users)]
    clubs = {}
    for document in database.clubs.find({"_id": {"$in": club_ids}}):
        clubs[(document["name"], document["owner_id"])] = document
    return clubs


def build_club_roles(club: dict) -> list:
    roles = [(club["owner"], "owner")]
    roles.extend((username, "moderator") for username in club["moderators"])
    roles.extend((username, "member") for username in club["members"])
    return roles


def build_membership_rows(club: dict, document: dict, users: dict, now: datetime) -> list:
    rows = []
    for number, (username, role) in enumerate(build_club_roles(club)):
        user = users[username]
        since = document["created_at"]
        if role != "owner":
            since = pick_time_between(max(user["created_at"], document["created_at"]), now, number)
        rows.append({"user_id": user["id"], "club_id": str(document["_id"]), "role": role, "since": since})
    return rows


def build_request_rows(usernames: list, document: dict, users: dict) -> list:
    return [{"user_id": users[username]["id"], "club_id": str(document["_id"])} for username in usernames]


def save_club_relationships(users: dict, now: datetime) -> list:
    documents = find_demo_club_documents(users)
    memberships = []
    join_requests = []
    invitations = []
    for club in demo_data.CLUBS:
        document = documents[(club["name"], users[club["owner"]]["id"])]
        memberships.extend(build_membership_rows(club, document, users, now))
        if club["visibility"] == "public":
            join_requests.extend(build_request_rows(club["join_requests"], document, users))
        invitations.extend(build_request_rows(club["invitations"], document, users))
    run_neo4j_query(SAVE_MEMBERSHIPS_QUERY, {"rows": memberships})
    run_neo4j_query(SAVE_JOIN_REQUESTS_QUERY, {"rows": join_requests})
    run_neo4j_query(SAVE_INVITATIONS_QUERY, {"rows": invitations})
    return list(documents.values())


def delete_club_leaderboard_caches(club_ids: list) -> None:
    cache_keys = []
    for club_id in club_ids:
        cache_keys.extend(build_leaderboard_cache_key(club_id, speed) for speed in SPEED_NAMES)
    if cache_keys:
        redis_client.delete(*cache_keys)


def save_clubs(users: dict, now: datetime) -> None:
    insert_missing_clubs(users, now)
    documents = save_club_relationships(users, now)
    delete_club_leaderboard_caches([str(document["_id"]) for document in documents])
    for document in documents:
        if document["visibility"] == "public":
            index_club({"id": str(document["_id"]), "name": document["name"], "description": document["description"], "visibility": "public"})


def find_friends(users: dict) -> dict:
    user_ids = [user["id"] for user in users.values()]
    friends = {}
    for row in run_neo4j_query(FIND_FRIENDS_QUERY, {"user_ids": user_ids}):
        friends.setdefault(row["user_id"], set()).add(row["friend_id"])
    return friends


def is_within_two_friend_steps(author_id: str, commenter_id: str, friends: dict) -> bool:
    author_friends = friends.get(author_id, set())
    if commenter_id in author_friends:
        return True
    for friend_id in author_friends:
        if commenter_id in friends.get(friend_id, set()):
            return True
    return False


def is_allowed_to_comment(note: dict, commenter_id: str, friends: dict) -> bool:
    author_id = note["author_id"]
    policy = note["comment_policy"]
    if commenter_id == author_id:
        return True
    if policy == "everyone":
        return True
    if policy == "friends":
        return commenter_id in friends.get(author_id, set())
    if policy == "friends_of_friends":
        return is_within_two_friend_steps(author_id, commenter_id, friends)
    return False


def build_note_plans(games: dict) -> list:
    plans = []
    for game_id, ply, policy, text in demo_data.ANNA_NOTES:
        if game_id in games:
            plans.append(("anna", game_id, ply, policy, text))
    game_ids = sorted(games)
    for number in range(GENERATED_NOTE_COUNT):
        row = demo_data.USERS[(number * 7 + 3) % len(demo_data.USERS)]
        game_id = game_ids[number % len(game_ids)]
        ply = None
        if number % 3 != 0:
            ply = number * 5 % (games[game_id] + 1)
        plans.append((row[0], game_id, ply, row[4], demo_data.NOTE_TEXTS[number % len(demo_data.NOTE_TEXTS)]))
    return plans


def build_note_documents(plans: list, users: dict, now: datetime) -> list:
    notes = []
    for number, (username, game_id, ply, policy, text) in enumerate(plans):
        author = users[username]
        notes.append({
            "_id": ObjectId(),
            "game_id": game_id,
            "author_id": author["id"],
            "author_username": username,
            "ply": ply,
            "text": text,
            "comment_policy": policy,
            "like_count": 0,
            "comment_count": 0,
            "created_at": pick_time_between(author["created_at"], now, number),
        })
    return notes


def choose_commenters(note: dict, number: int, user_ids: list, friends: dict) -> list:
    wanted = 1 + number % 5
    commenters = []
    for step in range(len(user_ids)):
        candidate_id = user_ids[(number * 11 + step * 7) % len(user_ids)]
        if len(commenters) < wanted and is_allowed_to_comment(note, candidate_id, friends):
            commenters.append(candidate_id)
    return commenters


def choose_likers(note: dict, number: int, user_ids: list) -> list:
    wanted = 1 + number * 7 % 9
    likers = []
    for step in range(len(user_ids)):
        candidate_id = user_ids[(number * 3 + step * 13) % len(user_ids)]
        if len(likers) < wanted and candidate_id != note["author_id"]:
            likers.append(candidate_id)
    return likers


def find_later_time(note: dict, user: dict, number: int, now: datetime) -> datetime:
    return pick_time_between(max(note["created_at"], user["created_at"]), now, number)


def build_comment_documents(notes: list, users_by_id: dict, friends: dict, now: datetime) -> list:
    user_ids = list(users_by_id)
    comments = []
    for number, note in enumerate(notes):
        for position, commenter_id in enumerate(choose_commenters(note, number, user_ids, friends)):
            commenter = users_by_id[commenter_id]
            comments.append({
                "note_id": str(note["_id"]),
                "author_id": commenter_id,
                "author_username": commenter["username"],
                "text": demo_data.COMMENT_TEXTS[(number + position) % len(demo_data.COMMENT_TEXTS)],
                "created_at": find_later_time(note, commenter, number + position, now),
            })
    return comments


def build_like_documents(notes: list, users_by_id: dict, now: datetime) -> list:
    user_ids = list(users_by_id)
    likes = []
    for number, note in enumerate(notes):
        for position, user_id in enumerate(choose_likers(note, number, user_ids)):
            created_at = find_later_time(note, users_by_id[user_id], number * 3 + position, now)
            likes.append({"note_id": str(note["_id"]), "user_id": user_id, "created_at": created_at})
    return likes


def set_note_counts(notes: list, comments: list, likes: list) -> None:
    notes_by_id = {str(note["_id"]): note for note in notes}
    for comment in comments:
        notes_by_id[comment["note_id"]]["comment_count"] += 1
    for like in likes:
        notes_by_id[like["note_id"]]["like_count"] += 1


def has_demo_notes(users: dict) -> bool:
    user_ids = [user["id"] for user in users.values()]
    return database.notes.find_one({"author_id": {"$in": user_ids}}, {"_id": True}) is not None


def build_users_in_order(users: dict) -> dict:
    users_by_id = {}
    for row in demo_data.USERS:
        user = users[row[0]]
        users_by_id[user["id"]] = user
    return users_by_id


def save_notes(users: dict, games: dict, now: datetime) -> None:
    if has_demo_notes(users) or not games:
        return None
    users_by_id = build_users_in_order(users)
    notes = build_note_documents(build_note_plans(games), users, now)
    comments = build_comment_documents(notes, users_by_id, find_friends(users), now)
    likes = build_like_documents(notes, users_by_id, now)
    set_note_counts(notes, comments, likes)
    database.notes.insert_many(notes)
    database.comments.insert_many(comments)
    database.likes.insert_many(likes)
    for note in notes:
        index_note(build_note_for_search(build_note(note)))


def find_games_missing_from_trending(trending_key: str, games: dict) -> list:
    demo_games = [game for game in demo_data.GAMES if game["id"] in games]
    pipeline = redis_client.pipeline(transaction=False)
    for game in demo_games:
        pipeline.zscore(trending_key, game["id"])
    scores = pipeline.execute()
    return [game for game, score in zip(demo_games, scores) if score is None]


def add_trending_views(games: dict) -> None:
    trending_key = build_trending_key(get_today_in_utc())
    missing = find_games_missing_from_trending(trending_key, games)
    if not missing:
        return None
    pipeline = redis_client.pipeline(transaction=True)
    for game in missing:
        pipeline.zincrby(trending_key, game["views"], game["id"])
    pipeline.expire(trending_key, TRENDING_SECONDS)
    pipeline.execute()
    updates = [UpdateOne({"_id": game["id"]}, {"$inc": {"view_count": game["views"]}}) for game in missing]
    database.games.bulk_write(updates)


def find_demo_note_ids(user_ids: list, game_ids: list) -> list:
    note_ids = set()
    for document in database.notes.find({"author_id": {"$in": user_ids}}, {"_id": True}):
        note_ids.add(str(document["_id"]))
    for document in database.notes.find({"game_id": {"$in": game_ids}}, {"_id": True}):
        note_ids.add(str(document["_id"]))
    return list(note_ids)


def count_by_note(collection, user_field: str, user_ids: list) -> dict:
    stages = [{"$match": {user_field: {"$in": user_ids}}}, {"$group": {"_id": "$note_id", "count": {"$sum": 1}}}]
    return {row["_id"]: row["count"] for row in collection.aggregate(stages)}


def build_count_fixes(counts: dict, count_field: str, deleted_note_ids: set) -> list:
    fixes = []
    for note_id, count in counts.items():
        if note_id not in deleted_note_ids:
            fixes.append(UpdateOne({"_id": ObjectId(note_id)}, {"$inc": {count_field: -count}}))
    return fixes


def fix_counts_on_other_notes(user_ids: list, note_ids: list) -> None:
    deleted_note_ids = set(note_ids)
    comment_counts = count_by_note(database.comments, "author_id", user_ids)
    like_counts = count_by_note(database.likes, "user_id", user_ids)
    fixes = build_count_fixes(comment_counts, "comment_count", deleted_note_ids)
    fixes.extend(build_count_fixes(like_counts, "like_count", deleted_note_ids))
    if fixes:
        database.notes.bulk_write(fixes)


def delete_demo_notes(user_ids: list, game_ids: list) -> int:
    note_ids = find_demo_note_ids(user_ids, game_ids)
    fix_counts_on_other_notes(user_ids, note_ids)
    database.comments.delete_many({"author_id": {"$in": user_ids}})
    database.likes.delete_many({"user_id": {"$in": user_ids}})
    database.comments.delete_many({"note_id": {"$in": note_ids}})
    database.likes.delete_many({"note_id": {"$in": note_ids}})
    database.notes.delete_many({"_id": {"$in": [ObjectId(note_id) for note_id in note_ids]}})
    for note_id in note_ids:
        remove_note_from_search(note_id)
    return len(note_ids)


def find_demo_player_usernames() -> list:
    usernames = {row[0] for row in demo_data.PLAYERS}
    pattern = "^" + DEMO_PLAYER_PREFIX
    for document in database.players.find({"_id": {"$regex": pattern}}, {"_id": True}):
        usernames.add(document["_id"])
    return sorted(usernames)


def find_demo_game_ids() -> list:
    game_ids = {game["id"] for game in demo_data.GAMES}
    game_ids.update(find_demo_games())
    return sorted(game_ids)


def delete_demo_sessions(user_ids: list) -> int:
    demo_user_ids = set(user_ids)
    session_keys = list(redis_client.scan_iter(match="session:*", count=REDIS_SCAN_COUNT))
    pipeline = redis_client.pipeline(transaction=False)
    for session_key in session_keys:
        pipeline.hget(session_key, "user_id")
    owner_ids = pipeline.execute()
    demo_keys = [key for key, owner_id in zip(session_keys, owner_ids) if owner_id in demo_user_ids]
    if demo_keys:
        redis_client.delete(*demo_keys)
    return len(demo_keys)


def remove_games_from_trending(game_ids: list) -> None:
    trending_keys = list(redis_client.scan_iter(match="trending:games:*", count=REDIS_SCAN_COUNT))
    if not trending_keys or not game_ids:
        return None
    pipeline = redis_client.pipeline(transaction=False)
    for trending_key in trending_keys:
        pipeline.zrem(trending_key, *game_ids)
    pipeline.execute()


def delete_demo_documents(user_ids: list, club_ids: list, player_usernames: list) -> None:
    database.clubs.delete_many({"_id": {"$in": [ObjectId(club_id) for club_id in club_ids]}})
    database.games.delete_many({"database_id": demo_data.DEMO_DATABASE_ID})
    database.games.delete_many({"_id": {"$regex": "^" + DEMO_GAME_PREFIX}})
    database.game_databases.delete_one({"_id": demo_data.DEMO_DATABASE_ID})
    database.players.delete_many({"_id": {"$in": player_usernames}})
    database.users.delete_many({"_id": {"$in": [ObjectId(user_id) for user_id in user_ids]}})


def reset_demo_data() -> dict:
    users = find_demo_users()
    user_ids = [user["id"] for user in users.values()]
    club_ids = [row["club_id"] for row in find_demo_clubs(users)]
    game_ids = find_demo_game_ids()
    player_usernames = find_demo_player_usernames()
    deleted_notes = delete_demo_notes(user_ids, game_ids)
    run_neo4j_query(DELETE_USER_NODES_QUERY, {"user_ids": user_ids})
    run_neo4j_query(DELETE_CLUB_NODES_QUERY, {"club_ids": club_ids})
    run_neo4j_query(DELETE_PLAYER_NODES_QUERY, {"usernames": player_usernames})
    delete_demo_documents(user_ids, club_ids, player_usernames)
    deleted_sessions = delete_demo_sessions(user_ids)
    remove_games_from_trending(game_ids)
    delete_club_leaderboard_caches(club_ids)
    for club_id in club_ids:
        remove_club_from_search(club_id)
    return {"users": len(user_ids), "clubs": len(club_ids), "games": len(game_ids), "notes": deleted_notes, "sessions": deleted_sessions}


def count_demo_data(users: dict) -> dict:
    user_ids = [user["id"] for user in users.values()]
    note_ids = [str(document["_id"]) for document in database.notes.find({"author_id": {"$in": user_ids}}, {"_id": True})]
    counts = {
        "users": len(users),
        "players": database.players.count_documents({"_id": {"$in": [row[0] for row in demo_data.PLAYERS]}}),
        "games": database.games.count_documents({"database_id": demo_data.DEMO_DATABASE_ID}),
        "clubs": len(find_demo_clubs(users)),
        "notes": len(note_ids),
        "comments": database.comments.count_documents({"note_id": {"$in": note_ids}}),
        "likes": database.likes.count_documents({"note_id": {"$in": note_ids}}),
    }
    counts.update(run_neo4j_query(COUNT_GRAPH_QUERY, {"user_ids": user_ids})[0])
    return counts


def seed_demo_data() -> list:
    now = get_time_as_stored_in_mongo()
    check_usernames_are_free()
    insert_missing_players()
    save_player_nodes()
    insert_missing_users(now)
    users = find_demo_users()
    save_user_nodes(users)
    link_users_to_players(users)
    index_users(users)
    fill_rating_leaderboards()
    skipped_games = insert_missing_games()
    games = find_demo_games()
    save_game_database(users, now)
    save_friendships(users, now)
    save_friend_requests(users)
    save_clubs(users, now)
    save_notes(users, games, now)
    add_trending_views(games)
    return skipped_games


def print_counts(title: str, counts: dict) -> None:
    print(title)
    for name, count in counts.items():
        print(f"  {name}: {count}")


def main() -> None:
    start_time = time.perf_counter()
    create_neo4j_constraints()
    if RESET_ARGUMENT in sys.argv[1:]:
        print_counts("Deleted demo data:", reset_demo_data())
    skipped_games = seed_demo_data()
    for problem in skipped_games:
        print(f"Skipped game {problem}")
    print_counts("Demo data now:", count_demo_data(find_demo_users()))
    print(f"Finished in {time.perf_counter() - start_time:.1f} seconds")
    print(f"Every demo user has the development password: {demo_data.DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
