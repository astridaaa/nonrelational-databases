# nonrelational-databases

## Start

Start every service (databases, backend and frontend) with Docker:

```
docker compose up -d --build
```

- App: http://localhost:5173
- API documentation (Swagger): http://localhost:8000/docs
- Project documents: [architecture](docs/architecture.md), [data model](docs/data-model.md), [API](docs/api.md), [presentation](docs/presentation.md)

To log in as a demo user, fill the demo data first (see below), then log in as `anna` with the password `chessgraph-demo`.

## Updating after a pull

If a pull adds or changes frontend packages (`frontend/package.json`), rebuild the frontend with a new `node_modules` volume:

```
docker compose up -d --build -V frontend
```

A plain `docker compose up -d --build` keeps the old `node_modules` volume, so the new packages are missing and the frontend fails to start.

## Pages

- Login: log in or register.
- Home (analysis board): the explorer of the chosen game database and, under it, the games that reached the position on the board (any move order), 10 per page. Clicking one opens it at that position.
- Games and game page: the demo games; a game page replays the moves (Left and Right arrow keys, Home and End), shows the Stockfish evaluation, the games of its database that reached the current position (this game is marked "open now") and the notes with comments and likes. `#/game/{id}/{ply}` opens a game at a half-move.
- Friends: friend requests, friends with mutual friends, and suggestions. `anna` has 4 incoming requests, `clara` has suggestions.
- Clubs: public clubs, my clubs, invitations and a form to create a club; a club page shows members, join requests, invitations and a rating leaderboard. `lukas` owns the public Vilnius Blitz Night, `piotr` the private Masters Analysis Circle, `anna` the Caro-Kann Club, to which `noah` is invited.
- Leaderboard: the top 50 players per speed and today's 10 most viewed games. The demo players (`demo_player_01` to `demo_player_10`) are generated test data with invented ratings.
- Reports: activity over time, community averages, actions by age group and by writers, game length and accuracy by opening; a player name box opens the player page.
- My data: download my notes, comments and likes as one JSON file.

## Demo data

Fill the databases with a small demo set (50 users, friendships, clubs, notes, comments, likes, 10 players and 8 famous games in the game database "Demo uploads"):

```
docker compose run --rm backend python -m app.scripts.seed_demo
docker compose run --rm backend python -m app.scripts.seed_demo --reset
```

Without `--reset` the script only adds what is missing, so running it twice changes nothing. `--reset` first deletes all demo data and then creates it again: the demo users with their notes, comments, likes, friendships, requests and sessions, the demo clubs, games, players, the game database `demo`, their trending entries and club leaderboard caches. Other users and their data are never touched. Demo data is marked: emails end in `@demo.chessgraph.test`, games are `demo_game_01` to `demo_game_08`, players `demo_player_01` to `demo_player_10`.

Every demo user has the development password `chessgraph-demo`.

| User     | Shows                                                                                                                                                                |
| -------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `anna`   | The author. Has a note with each comment policy on the Morphy Opera game (`demo_game_01`), owns the Caro-Kann Club, has 4 incoming friend requests.                  |
| `boris`  | Anna's friend: may comment on her everyone, friends and friends of friends notes.                                                                                    |
| `clara`  | Boris's friend, not Anna's: may comment on Anna's friends of friends note, refused on the friends note. Has friend suggestions and Boris as mutual friend with Anna. |
| `dmitri` | A stranger to all three: refused on every note of Anna except the everyone note.                                                                                     |
| `lukas`  | Owner of the public club Vilnius Blitz Night, whose club leaderboard ranks 5 members.                                                                                |
| `piotr`  | Owner of the private club Masters Analysis Circle.                                                                                                                   |
| `marta`  | Has 5 friends and moderates Vilnius Blitz Night.                                                                                                                     |
| `noah`   | Invited to the Caro-Kann Club and waiting for Anna to accept his friend request.                                                                                     |
| `felix`  | Linked to the player `demo_player_07`, top of the Vilnius Blitz Night blitz leaderboard.                                                                             |

## Demo events

After the demo data, create the events that the reports count:

```
docker compose run --rm backend python -m app.scripts.seed_events
docker compose run --rm backend python -m app.scripts.seed_events --reset
```

These events are generated test data, spread over the last 60 days. Registrations, notes, comments, likes, friendships and clubs follow the demo records; logins, game views, searches and opening explorations are invented with a fixed random seed. Without `--reset` nothing is added when the demo events already exist; `--reset` deletes the events of the demo users (also those recorded while using the app as a demo user) and creates them again.

## Search indexes

If the search index definitions change, rebuild the indexes from MongoDB (events are not touched):

```
docker compose run --rm backend python -m app.scripts.reindex
```

## Lichess import

Download a Lichess file (for example `lichess_db_standard_rated_2018-01.pgn.zst` from https://database.lichess.org) into the `data/` folder, start the backend, then import:

```
docker compose up -d --build backend
docker compose run --rm importer
docker compose run --rm -e IMPORT_GAME_LIMIT=100000 importer
docker compose run --rm importer --reset
```

- The importer reads `data/lichess_db_standard_rated_2018-01.pgn.zst` as a stream and stops after `IMPORT_GAME_LIMIT` kept games (5000 by default). A partly downloaded file is fine: the import stops cleanly where the file ends.
- Only games with Stockfish evaluations (`%eval`), at least 10 half-moves, a result, both ratings and a bullet, blitz, rapid or classical time control are kept.
- Running it again adds only games that are not in MongoDB yet, so nothing is counted twice.
- `--reset` first deletes all Lichess data (games, players, their search documents, the Lichess opening graph and `PLAYED_AGAINST`) and then imports again. The demo data is never touched. `docker compose run --rm -e IMPORT_GAME_LIMIT=0 importer --reset` only deletes.
- The importer uses the backend image, so rebuild the backend (`docker compose up -d --build backend`) after changing the code.
- The opening graph counts every move of every game. Measured: 5000 games in 26 seconds (294677 `MOVE` relationships), 20000 games in 97 seconds (1149092). Expect about 8 to 10 minutes and about 5.7 million `MOVE` relationships for 100000 games.

## Position keys for older games

Every game saved by the importer, a PGN upload or the demo script has `position_keys`, which "Games with this position" needs. Games saved before that field existed get it with:

```
docker compose run --rm backend python -m app.scripts.add_position_keys
```

It reads only games without the field (through the `position_keys` index), in batches of 1000, and deletes the cached answers of each database it changed. Running it again changes nothing. It does not change the Neo4j opening graph.

## Smoke tests

Start the stack, then run the tests in their own small container (nothing is installed on the laptop):

```
docker compose up -d --build
docker compose run --rm --build tests
```

The tests in `tests/` call the running API (`http://localhost:8000/api/v1`, reached as `http://backend:8000/api/v1` inside Compose). Tests that need Lichess games, including the reports, are skipped until the Lichess import has run. Each run registers one new user named `smoke_...` and records a few events, and these stay in the databases.
