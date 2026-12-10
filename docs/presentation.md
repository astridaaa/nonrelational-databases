# ChessGraph presentation

At most 10 minutes plus questions.

| Time | Content | Material |
|---|---|---|
| 0:00 to 1:00 | what ChessGraph is, where the data comes from | Lichess database (CC0) |
| 1:00 to 3:00 | architecture and communication | `architecture.md` |
| 3:00 to 5:00 | database models and why each database | `data-model.md` |
| 5:00 to 6:00 | API | Swagger, http://localhost:8000/docs |
| 6:00 to 9:30 | live demo | below |
| 9:30 to 10:00 | requirement checklist | below |

Say once during the talk: **the users, friendships, clubs, notes, comments, likes, demo players and events are generated test data.** The games, players and opening statistics of `lichess` come from the real Lichess database.

## Before the demo

1. `docker compose up -d`, then http://localhost:8000/api/v1/health says `ok`.
2. Demo data, then events (events cover the last 60 days before they are created, so create them close to the talk):
   `docker compose run --rm backend python -m app.scripts.seed_demo`
   `docker compose run --rm backend python -m app.scripts.seed_events --reset`
3. Lichess games are imported (README.md).
4. A small `.pgn` file is ready on the laptop. One uploaded database already exists, to switch to in step 1 (**Demo uploads** has no opening graph, so it shows no games).
5. Three browser windows that do not share a login (normal, private, another browser): `anna`, `clara`, `dmitri`. Password `chessgraph-demo`.
6. Open the **Under the hood** panel (button in the corner) in the `anna` window.

## Demo steps

### 1. Analysis board (Neo4j, Redis, Stockfish)

1. As `anna` open **Home**. The game database is **Lichess**.
2. Play `e4`, then `c5` on the board, or click them in the follow-up list.
3. Click **Previous**, then **Next**.
4. Under **Games with this position**, click a game: it opens at this position, marked in its own list as **open now**. Press **End** and the list shrinks to this one game.
5. Go back to **Home**, choose the uploaded database in **Game database**, then go back to Lichess.

Say: "Each position is a node in Neo4j and each move a relationship that counts games and results, for every move of every game. The follow-ups are ordered by how often they were played. The list of games comes from MongoDB: each game keeps one number per position, so one indexed query finds every game that reached this position, whatever the move order. Stockfish evaluates the position and every follow-up. The first request of a position says MISS, the repeated one HIT, because Redis answered."

Show in the panel: Neo4j and Redis badges, `MISS` then `HIT`. If the first call already says `HIT`, play a rarer line.

### 2. Upload a PGN file (MongoDB, Elasticsearch, Neo4j, Redis)

1. **Databases**, type a name in **New database name**, click **Create database**. Use a new database: games that are already in a database are not counted again.
2. Choose the file, click **Upload PGN**, wait until the status is `ready`.
3. **Home**, choose the new database and play its first moves.

Say: "The API answers at once with 202 and imports in the background. A Redis lock allows one import per database. The same saving code as the importer writes the games to MongoDB, indexes them in Elasticsearch and counts the moves in Neo4j."

### 3. Search with a typo (Elasticsearch, Redis)

1. **Search**, type `sicilain defense`, click **Search**.
2. Click a value in the counts on the right, for example `blitz`.
3. Open a game, step through it with the arrow keys.

Say: "The word is misspelled and still found. Filters and counts come from Elasticsearch, and the found words are highlighted. The game itself is read from MongoDB."

### 4. Who may comment (MongoDB, Neo4j)

1. As `anna` open http://localhost:5173/#/game/demo_game_01.
2. Write a note, **Who may comment**: Friends of friends.
3. In the `clara` window open the same game, **Comments** on that note, write a comment. It is saved.
4. In the `dmitri` window do the same. It is refused with 403.

Say: "The note and the comment are MongoDB documents. The permission is a Neo4j question: is there a friendship path of one or two steps? `clara` is a friend of `boris`, who is `anna`'s friend. `dmitri` is not connected like that."

### 5. Reports (Elasticsearch, Neo4j, MongoDB)

1. **Reports**, under **Player reports** type `Pepsi1`, click **Open player**. Show the rating chart, accuracy and openings.
2. Back on **Reports**: activity over time, community averages, actions by age group.

Say: "Player reports are aggregations over two documents per game. Activity reports count events. Friends per user comes from Neo4j and comments per note from MongoDB."

`Pepsi1` has an opening with at least 5 games in the 5000 game import. After a different import, check the page before the talk.

### 6. Graph and leaderboard (Neo4j, Redis)

1. In the `clara` window open **Friends** and show **People you may know**.
2. Open the player `Pepsi1`, under **Path to another player** type `Mihailmlp`, click **Find path**. Check this pair before the talk.
3. **Leaderboard**: ratings per speed and trending games.

Say: "Suggestions and the path are walks over relationships. The leaderboard is a Redis sorted set, filled from MongoDB. The demo players in it have invented ratings."

## Requirement checklist

| Requirement | Where |
|---|---|
| Backend, frontend, API documentation | FastAPI, React, Swagger, `docs/api.md` |
| Non-relational operational database | MongoDB and Neo4j |
| Large data model | users, players, databases, games, notes, comments, likes, clubs, friendships, memberships, opening graph, events |
| Redis cache | explorer, evaluations, search, reports, player statistics, club leaderboard |
| Redis temporary storage and locks | sessions, rate limits, three kinds of locks |
| Git | one repository, branches, two authors |
| Analytics | events and reports in Elasticsearch |
| Full-text search | Elasticsearch |

## Questions to prepare

**Why two operational databases?** Documents and relationships are different shapes. A game or a note is read as a whole, which suits MongoDB. Friends of friends, shortest paths and following moves are graph walks, which suit Neo4j. Each fact has one source of truth, so they do not duplicate each other.

**Why not a relational database?** It could store this data, but friends of friends and paths between players become repeated self joins or recursive queries, and games with missing fields and a list of moves fit documents better. The course also requires a non-relational operational database.

**What happens if Redis restarts?** We treat everything in it as losable. Users may have to log in again, caches fill again, a missing leaderboard is rebuilt from MongoDB on the next request, today's trending list and rate limit counters can start from zero, and locks expire anyway. Redis may restore a snapshot, but we do not depend on it. While it is down, login and everything behind it answers 503, and public reads work without cache.

**How does Elasticsearch stay in step with MongoDB?** We write to MongoDB first and update Elasticsearch in a background task after the response. This is **eventual consistency**: for a moment search can be behind. If the update fails, MongoDB is still right and the reindex script rebuilds the indexes. Events are the exception: they live only in Elasticsearch.

**What do the locks protect?** A **lost update** or double action happens when two requests read the same state and both act on it. `lock:friend` stops a friend request being accepted twice, `lock:club_request` stops two moderators approving the same request (one gets 409), `lock:database_import` stops two imports into one database. They are `SET NX EX`, so a crashed request cannot hold a lock for ever.

**Are the locks perfect?** No. The release is a plain `DELETE`, so a request that ran longer than the lock lifetime could remove the next holder's lock, and a single Redis node is not a distributed lock. The Neo4j accept and approve queries also use `MERGE`, which limits the damage.

**What about counters without locks?** `like_count`, `comment_count` and `view_count` use atomic `$inc`, so parallel requests are not lost. A unique index allows one like per user. Join requests and invitations take a write lock on the user node inside one Neo4j statement.

**What is the CAP and PACELC choice?** We run one node of each, so we cannot show a partition. Replicated, MongoDB and Neo4j favour consistency (PC/EC), which suits accounts and permissions. Redis and Elasticsearch favour availability and low latency (PA/EL), which suits caches and search where a slightly old answer is acceptable. See `architecture.md`.

**Why store every move in the opening graph, when later positions are mostly unique?** So the analysis board has statistics to the end of a game, also for positions only one game reached. It costs size: with 100000 games the graph grows from about 3 million to about 5.7 million `MOVE` relationships, and the import stays linear (about 5 seconds per 1000 games). Reads stay fast because the explorer starts at one `Position` found through its unique constraint.

**Why are "games with this position" in MongoDB and not in Neo4j?** A `MOVE` relationship counts games but does not say which games. Listing them needs the game ids, so each game keeps an array of position numbers and a multikey index on `database_id` + `position_keys` + `played_at` + `_id` answers with the newest first, without sorting in memory (`explain` shows `IXSCAN`, no `SORT`).

**Why is the explorer ordered by games and not by win rate?** The product shows what people play. A move with one game and one win would top a win rate list.
