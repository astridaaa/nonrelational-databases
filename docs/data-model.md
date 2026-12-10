# ChessGraph data model

## MongoDB (database `chessgraph`)

| Collection | `_id` | Fields |
|---|---|---|
| `users` | ObjectId | username, email (lower case), password_hash (bcrypt), display_name, birth_year, country, player_username, default_comment_policy, created_at |
| `players` | player username | ratings {bullet, blitz, rapid, classical}, games_count |
| `game_databases` | `lichess`, `demo` or an id as text (`masters` is reserved; there is no masters import yet) | name, source (`lichess`, `masters`, `upload`), owner_id, status (`importing`, `ready`, `failed`), games_count, created_at |
| `games` | Lichess game id, or SHA-1 of database id, headers and moves | database_id, white {username, rating, rating_change}, black {the same}, result, termination, time_control, speed, played_at, eco_code, opening_name, moves [SAN], ply_count, position_keys [one number per position, starting position first], evaluations [centipawns, White's side], accuracy {white, black}, view_count |
| `notes` | ObjectId | game_id, author_id, author_username, ply, text, comment_policy, like_count, comment_count, created_at |
| `comments` | ObjectId | note_id, author_id, author_username, text, created_at |
| `likes` | ObjectId | note_id, user_id, created_at |
| `clubs` | ObjectId | name, description, visibility (`public`, `private`), owner_id, created_at |

`position_keys` holds one number per position of the game, starting position first, so the array index is the half-move. The number is the Zobrist hash of the board (`chess.polyglot.zobrist_hash`, stored as a signed 64-bit number because MongoDB has no unsigned one), made by `compute_position_key` in `backend/app/importer/game_parsing.py`. It ignores move counters, and an en passant square counts only when the capture is legal (the same rule as `board.epd()`), so a position reached by different move orders has one number. Only `GET /position-games` reads it; every other query leaves it out.

`author_username` is copied into notes and comments (usernames never change), so a list needs no second query. Club members are not here; they are in Neo4j.

### Indexes (`mongo/indexes.js`)

| Collection | Index | Serves |
|---|---|---|
| `users` | `username` unique, `email` unique | login, no double accounts |
| `players` | `ratings.bullet`, `ratings.blitz`, `ratings.rapid`, `ratings.classical` (each descending) | filling the Redis leaderboards |
| `games` | `database_id`, `played_at` desc, `_id` desc | game list of one database |
| `games` | `played_at` desc, `_id` desc | game list of all databases |
| `games` | `database_id`, `position_keys`, `played_at` desc, `_id` desc | games that reached a position, newest first (multikey: one entry per position of each game) |
| `games` | `eco_code`; `white.username`; `black.username`; `speed` | lookups by these fields |
| `notes` | `game_id`, `created_at` desc, `_id` desc | notes of a game |
| `notes` | `author_id`, `created_at` desc, `_id` desc | export of my notes |
| `comments` | `note_id`, `created_at`, `_id` | comments of a note, oldest first |
| `comments` | `author_id`, `created_at` desc, `_id` desc | export of my comments |
| `likes` | `note_id`, `user_id` unique | one like per user per note |
| `likes` | `user_id`, `created_at` desc, `_id` desc | export of my likes |
| `clubs` | `visibility`, `created_at` desc, `_id` desc | list of public clubs |

## Neo4j

### Nodes and unique constraints

| Node | Properties | Unique |
|---|---|---|
| `User` | id (the MongoDB id), username | `id` |
| `Player` | username | `username` |
| `Club` | id, name, visibility | `id` |
| `Position` | key (`board.epd()`) | `key` |

### Relationships

| Relationship | Properties | Notes |
|---|---|---|
| `(User)-[:FRIEND]-(User)` | since | stored once, read in both directions |
| `(User)-[:FRIEND_REQUEST]->(User)` | none | deleted on accept or decline |
| `(User)-[:MEMBER_OF]->(Club)` | role (`owner`, `moderator`, `member`), since | |
| `(User)-[:JOIN_REQUEST]->(Club)` | none | |
| `(User)-[:INVITED]->(Club)` | none | |
| `(User)-[:PLAYS_AS]->(Player)` | none | the user's linked player |
| `(Player)-[:PLAYED_AGAINST]-(Player)` | games | one per pair, Lichess only |
| `(Position)-[:MOVE]->(Position)` | database_id, san, games, white_wins, draws, black_wins | one per game database for each move, every half-move of every game |

## Redis

| Key | Type | Lifetime | Holds |
|---|---|---|---|
| `session:{token}` | hash | 24 hours | user_id, username, created_at |
| `cache:opening:{database_id}:{position_key}` | JSON string | 1 hour | explorer answer; deleted after an upload or import of that database |
| `cache:position_games:{database_id}:{position_key}:{page}:{page_size}` | JSON string | 5 minutes | one page of games with a position (`position_key` is the Zobrist number); deleted with the explorer cache of that database |
| `cache:evaluation:{position_key}` | JSON string | 7 days | Stockfish result |
| `cache:search:{query_hash}` | JSON string | 60 seconds | search answer |
| `cache:report:{name}:{params_hash}` | JSON string | 5 minutes | report answer |
| `cache:player:{username}` | JSON string | 5 minutes | player statistics |
| `cache:club_leaderboard:{club_id}:{speed}` | JSON string | 5 minutes | club leaderboard |
| `leaderboard:rating:{speed}` | sorted set | none | player username scored by rating; refilled from MongoDB when missing |
| `leaderboard:rating:{speed}:filling:{random}` | sorted set | 10 minutes | a leaderboard being filled, then renamed over the real key |
| `trending:games:{date}` | sorted set | 48 hours | views per game for one UTC date |
| `rate_limit:{action}:{user_or_ip}:{minute}` | counter | 60 seconds | `login` 10 per minute per IP, `search` 60 per minute |
| `lock:friend:{smaller_id}:{larger_id}` | `SET NX EX` | 10 seconds | one accept of a friend request at a time |
| `lock:club_request:{club_id}:{user_id}` | `SET NX EX` | 10 seconds | one approval or accept at a time |
| `lock:database_import:{database_id}` | `SET NX EX` | 10 minutes | one upload per database at a time |

## Elasticsearch

Every index has one shard, no replicas and a strict mapping (`backend/app/db/search_client.py`). "name" below means a `text` field with a `keyword` subfield (filtering, grouping) and an edge n-gram `suggest` subfield (suggestions).

| Index | One document per | Fields |
|---|---|---|
| `games` | game | database_id, result, eco_code, speed (keyword); white, black, opening_name (name); white_rating, black_rating, ply_count (integer); played_at (date); moves (text, split on spaces) |
| `player_games` | player in a Lichess game (two per game) | database_id, game_id, player, color, opponent, outcome (`win`, `loss`, `draw`), eco_code, speed (keyword); opening_name (name); rating, ply_count (integer); accuracy (float); played_at (date) |
| `players` | player | username (name); ratings.bullet, blitz, rapid, classical, games_count (integer) |
| `users` | registered user | username, display_name (name); never email or password |
| `clubs` | public club | name (name); description (text) |
| `notes` | note | text (text); game_id (keyword); author_username (name); created_at (date) |
| `events` | user action | time (date); type, user_id, age_group, target_type, target_id (keyword) |

Event types: `register`, `login`, `game_view`, `search`, `opening_explore`, `note_create`, `comment_create`, `like`, `friend_request`, `friend_accept`, `club_create`, `club_join`, `pgn_upload`.

Age groups: `under_18`, `18_24`, `25_34`, `35_plus`, empty when not logged in.

All indexes except `events` are copies and can be rebuilt from MongoDB with `app.scripts.reindex`.
