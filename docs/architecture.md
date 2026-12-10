# ChessGraph architecture

ChessGraph is a chess analysis and study platform. The centre is the analysis board; friends, clubs and notes support it.

## Diagram

```
Browser (React + Vite, port 5173)
      |  REST + JSON  (http://localhost:8000/api/v1)
      v
Backend (FastAPI, port 8000) ----> Stockfish (a program inside the backend container)
      |
      |----> MongoDB          documents (source of truth)
      |----> Neo4j            relationships and the opening graph
      |----> Redis            sessions, cache, leaderboards, trending, rate limits, locks
      |----> Elasticsearch    search, events, reports

Importer (same image as the backend, run on request):
data/*.pgn.zst ----> MongoDB, Elasticsearch, Neo4j, Redis
```

The browser talks only to the backend. The databases never talk to each other; the backend moves data between them.

## Services (Docker Compose)

| Service | Port | What it does |
|---|---|---|
| `frontend` | 5173 | React pages, `chess.js`, `react-chessboard`, Recharts |
| `backend` | 8000 | FastAPI, Swagger at `/docs`, `python-chess`, Stockfish |
| `mongo` | 27017 | documents |
| `mongo_indexes` | none | creates the MongoDB indexes from `mongo/indexes.js`, then stops |
| `neo4j` | 7474, 7687 | graph |
| `redis` | 6379 | temporary data |
| `elasticsearch` | 9200 | one node, search and events |
| `importer` | none | Lichess import, profile `import` |
| `tests` | none | smoke tests, profile `tests` |

Database ports are published to `127.0.0.1` only, because MongoDB, Redis and Elasticsearch run without a password. This setup is for local development.

Backend code has three layers: `routers` receive requests, `services` hold the logic and queries, `db` holds the connections.

## What each database does and why

| Database | Holds | Why this one |
|---|---|---|
| MongoDB (source of truth) | users, players, game databases, games, notes, comments, likes, clubs | a game is one document with its moves and evaluations and is read as a whole; imported games often miss fields; atomic `$inc` for counters; unique indexes stop double likes and double usernames |
| Neo4j (source of truth for relationships) | friendships, requests, club membership and roles, opening graph, who played whom | friends of friends, suggestions, shortest path and "which moves follow this position" are walks over relationships, not table joins |
| Redis | sessions, caches, rating leaderboards, trending games, rate limit counters, locks | in memory, keys with a lifetime, sorted sets for rankings, `SET NX EX` for locks |
| Elasticsearch | search indexes (copies) and events (only here) | full-text search with typo tolerance, suggestions, highlights, facet counts, and aggregations for reports |

The opening graph works as follows: a node is a position (`board.epd()`, so move order does not matter) and a `MOVE` relationship counts games and results per game database. It covers every move of every imported game, so statistics continue to the end of a game.

"Games with this position" works in MongoDB instead: every game keeps `position_keys`, one Zobrist number per position, and one indexed `find` on `database_id` + `position_keys` lists the games that reached the position on the board, by any move order, with the half-move where they reached it.

## How data reaches each database

**Normal requests.** The API writes to MongoDB or Neo4j first. After the response is sent, FastAPI `BackgroundTasks` update Elasticsearch (users, notes, public clubs) and record events.

**Lichess importer.** It reads the compressed file as a stream and keeps games with evaluations, at least 10 half-moves, a result, both ratings and a bullet, blitz, rapid or classical time control. In batches of 1000 games it:

1. drops games that already exist in MongoDB,
2. inserts the new games into MongoDB,
3. indexes them in `games`, counts the opening moves and writes them to Neo4j with one `UNWIND` query per part,
4. indexes `player_games`, updates `PLAYED_AGAINST` and the `players` collection.

After the last batch it fills the Redis leaderboards, indexes the changed players and deletes the cached explorer and position game answers of `lichess`.

**PGN upload.** Only the owner of a database, at most 5 MB, the first 2000 games. The API answers 202 and imports in the background under the lock `lock:database_import:{database_id}`: MongoDB, the `games` index and the opening graph. Uploaded games do not create players or `player_games` documents, so player pages are about Lichess games.

**Reindex.** `python -m app.scripts.reindex` deletes and rebuilds the search indexes from MongoDB. Events are not rebuilt, because they exist only in Elasticsearch.

## Consistency

- MongoDB to Elasticsearch is **eventually consistent**. A new document is searchable a moment after the response, and search answers are cached for 60 seconds.
- If Elasticsearch is not available when a background task runs, the MongoDB write still stands. The event is lost and logged; a missed search document is repaired by the reindex script.
- There is no transaction across databases. For register and club creation, a Neo4j failure deletes the new MongoDB document again and the API answers 503.
- Caches can be old until they expire: explorer 1 hour and games with a position 5 minutes (both deleted after an upload or import), player statistics, reports and club leaderboard 5 minutes, search 60 seconds.

## CAP and PACELC

This project runs **one node of each database**, so there is no network partition between replicas to observe. The table says how each product behaves when it is replicated, and why that fits the data we give it. CAP: during a partition choose consistency (C) or availability (A). PACELC adds: else, choose latency (L) or consistency (C).

| Database | CAP | PACELC | Meaning and why it fits |
|---|---|---|---|
| MongoDB (replica set, majority writes) | CP | PC/EC | only the side with a majority has a primary. Accounts, games and notes must not diverge. |
| Neo4j (cluster, Enterprise edition; we run Community) | CP | PC/EC | writes need a majority. Memberships and friendships decide permissions. |
| Redis (asynchronous replication) | AP | PA/EL | fast, but an acknowledged write can be lost on failover. We store only data that can be lost. |
| Elasticsearch | leans AP for reads | PA/EL | replica shards can keep answering searches that are slightly old, and new documents appear after a refresh. Search and reports accept that. Writes need an elected master. |

These are the usual classifications; real behaviour depends on the read and write settings.

## When one database is down

Connection errors become `503` with `{"detail": "... is not available right now, please try again"}` (handlers in `backend/app/main.py`). Routes that do not need the stopped database keep working. `GET /health` answers 503 and names the database that is down.

| Down | Stops | Keeps working |
|---|---|---|
| MongoDB | accounts, games, notes, clubs, any request with a login token | Stockfish evaluation, search without a token, reports from Elasticsearch, cached explorer answers |
| Neo4j | explorer on a cache miss, friends, clubs, player path, register, uploads and imports, comments under a friends policy | login, games, search, reports from Elasticsearch, evaluation |
| Redis | login and everything that needs it, trending, rating leaderboard, uploads, locks | games, explorer, search, reports and evaluation without cache; search has no rate limit |
| Elasticsearch | search, suggestions, player games and statistics, reports R1 to R5 and R7 (unless cached), uploads and imports | everything else; events from that time are lost |

The backend creates the Neo4j constraints and the search indexes when it starts, so it cannot start while Neo4j or Elasticsearch is down. Compose restarts it until it succeeds.
