# nonrelational-databases

## Start

Start every service (databases, backend and frontend) with Docker:

```
docker compose up -d --build
```

- App: http://localhost:5173
- API documentation (Swagger): http://localhost:8000/docs

To log in as a demo user, fill the demo data first (see below), then log in as `anna` with the password `chessgraph-demo`.

The Games page lists the demo games; open one to replay it. On the game page the Left and Right arrow keys step through the moves, Home and End jump to the start and the end.

The Friends page shows friend requests, your friends and suggestions; people can be added from the suggestions. The demo user `anna` has 4 incoming requests and `clara` has suggestions.

The Clubs page lists public clubs, my clubs and my invitations, and has a form to create a club; a club page shows members, join requests, invitations and a rating leaderboard. Demo users: `lukas` owns the public club Vilnius Blitz Night (with a leaderboard), `piotr` owns the private Masters Analysis Circle, and `anna` owns the Caro-Kann Club, to which `noah` is invited.

## Demo data

Fill the databases with a small demo set (50 users, friendships, clubs, notes, comments, likes, 10 players and 8 famous games in the game database "Demo uploads"):

```
docker compose run --rm backend python -m app.scripts.seed_demo
docker compose run --rm backend python -m app.scripts.seed_demo --reset
```

Without `--reset` the script only adds what is missing, so running it twice changes nothing. `--reset` first deletes all demo data and then creates it again: the demo users with their notes, comments, likes, friendships, requests and sessions, the demo clubs, games, players, the game database `demo`, their trending entries and club leaderboard caches. Other users and their data are never touched. Demo data is marked: emails end in `@demo.chessgraph.test`, games are `demo_game_01` to `demo_game_08`, players `demo_player_01` to `demo_player_10`. Events for the reports are not generated yet.

Every demo user has the development password `chessgraph-demo`.

| User | Shows |
|---|---|
| `anna` | The author. Has a note with each comment policy on the Morphy Opera game (`demo_game_01`), owns the Caro-Kann Club, has 4 incoming friend requests. |
| `boris` | Anna's friend: may comment on her everyone, friends and friends of friends notes. |
| `clara` | Boris's friend, not Anna's: may comment on Anna's friends of friends note, refused on the friends note. Has friend suggestions and Boris as mutual friend with Anna. |
| `dmitri` | A stranger to all three: refused on every note of Anna except the everyone note. |
| `lukas` | Owner of the public club Vilnius Blitz Night, whose club leaderboard ranks 5 members. |
| `piotr` | Owner of the private club Masters Analysis Circle. |
| `marta` | Has 5 friends and moderates Vilnius Blitz Night. |
| `noah` | Invited to the Caro-Kann Club and waiting for Anna to accept his friend request. |
| `felix` | Linked to the player `demo_player_07`, top of the Vilnius Blitz Night blitz leaderboard. |
