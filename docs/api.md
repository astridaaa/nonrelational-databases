# ChessGraph API

Base address: `http://localhost:8000/api/v1`. **Swagger at http://localhost:8000/docs has the details**: parameters, request bodies and answer models.

## Common rules

- JSON in and out. Errors look like `{"detail": "message"}`.
- Login: send `Authorization: Bearer <token>` from `POST /auth/login` or `POST /auth/register`.
- Login column: `yes` token required, `optional` works without but uses a token if sent, `no`.
- Paged lists use `page` and `page_size` (default 20, largest 100).
- Any address can answer 400 (bad input), and 503 when a database it needs is not available. Addresses with required login also answer 401.
- 429 comes with a `Retry-After` header in seconds.
- Every response has `X-DB-Trace` and `X-Response-Time-Ms`; `X-Cache` (`HIT` or `MISS`) only when a cache was checked.

The error column lists the other main errors.

## Accounts

| Method and address | Login | Purpose | Main errors |
|---|---|---|---|
| `POST /auth/register` | no | create an account and log in | 409 username or email taken |
| `POST /auth/login` | no | log in | 401 wrong name or password, 429 |
| `POST /auth/logout` | yes | delete the session | |
| `GET /me` | yes | my profile | |
| `PATCH /me` | yes | change my profile | |
| `GET /me/export` | yes | download my notes, comments and likes | |
| `GET /users/{user_id}` | no | public profile of a user | 404 |

## Games, notes and trending

| Method and address | Login | Purpose | Main errors |
|---|---|---|---|
| `GET /games?database_id=` | no | list games, newest first | |
| `GET /games/{game_id}` | optional | one game with moves and evaluations; counts a view | 404 |
| `GET /trending-games` | no | 10 most viewed games today | |
| `GET /position-games?fen=&database_id=` | no | games of a database that reached a position (any move order), newest first, each with `ply` | 400 invalid position or beyond the 10000th result, 404 unknown database |
| `GET /games/{game_id}/notes` | no | notes on a game | 404 |
| `POST /games/{game_id}/notes` | yes | write a note | 400 `ply` outside the game, 404 |
| `GET /notes/{note_id}` | no | one note | 404 |
| `PATCH /notes/{note_id}` | yes, author | change text or comment policy | 403, 404 |
| `DELETE /notes/{note_id}` | yes, author | delete a note with comments and likes | 403, 404 |
| `GET /notes/{note_id}/comments` | no | comments, oldest first | 404 |
| `POST /notes/{note_id}/comments` | yes, if allowed | comment | 403 the policy refuses, 404 |
| `POST /notes/{note_id}/like` | yes | like | 404, 409 already liked |
| `DELETE /notes/{note_id}/like` | yes | remove my like | 404 not liked |

## Friends

| Method and address | Login | Purpose | Main errors |
|---|---|---|---|
| `GET /friends` | yes | my friends | |
| `DELETE /friends/{user_id}` | yes | remove a friend | 404 not friends |
| `GET /friends/requests` | yes | incoming and outgoing requests | |
| `POST /friends/requests/{user_id}` | yes | send a request | 400 yourself, 404, 409 already sent or friends |
| `POST /friends/requests/{user_id}/accept` | yes | accept | 404 no request, 409 already being accepted |
| `POST /friends/requests/{user_id}/decline` | yes | decline | 404 no request |
| `GET /friends/suggestions` | yes | people I may know | |
| `GET /friends/mutual/{user_id}` | yes | mutual friends | 400 yourself, 404 |

## Clubs

A private club answers 404 on every club address to anyone who is not a member. An invited user sees it only in the invitations list and can accept.

| Method and address | Login | Purpose | Main errors |
|---|---|---|---|
| `GET /clubs` | no | public clubs | |
| `POST /clubs` | yes | create a club | |
| `GET /clubs/mine` | yes | my clubs | |
| `GET /clubs/invitations` | yes | clubs that invited me | |
| `GET /clubs/{club_id}` | yes | club with members | 404 |
| `DELETE /clubs/{club_id}` | yes, owner | delete the club | 403, 404 |
| `GET /clubs/{club_id}/join-requests` | yes, owner or moderator | pending requests | 403, 404 |
| `POST /clubs/{club_id}/join-requests` | yes | ask to join | 404, 409 member, asked or invited |
| `POST /clubs/{club_id}/join-requests/{user_id}/approve` | yes, owner or moderator | approve | 403, 404, 409 already being handled |
| `POST /clubs/{club_id}/join-requests/{user_id}/reject` | yes, owner or moderator | reject | 403, 404 |
| `POST /clubs/{club_id}/invitations/{user_id}` | yes, owner or moderator | invite a user | 403, 404, 409 member or invited |
| `POST /clubs/{club_id}/invitations/accept` | yes | accept an invitation | 404 no invitation, 409 |
| `PATCH /clubs/{club_id}/members/{user_id}` | yes, owner | change a role | 403, 404 |
| `DELETE /clubs/{club_id}/members/{user_id}` | yes, owner, moderator or yourself | remove a member or leave | 403, 404 |
| `GET /clubs/{club_id}/leaderboard?speed=` | yes | members ranked by their player's rating | 404 |

## Leaderboard, engine and health

| Method and address | Login | Purpose | Main errors |
|---|---|---|---|
| `GET /leaderboard?speed=` | no | top 50 players of a speed | |
| `GET /engine/evaluation?fen=` | no | Stockfish evaluation, from White's side | 400 invalid position, 503 engine busy |
| `GET /health` | no | state of the four databases | 503 one is down |

## Game databases and openings

| Method and address | Login | Purpose | Main errors |
|---|---|---|---|
| `GET /game-databases` | no | list databases with status and number of games | |
| `POST /game-databases` | yes | create my database | |
| `POST /game-databases/{database_id}/pgn-uploads` | yes, owner | upload a `.pgn` file (answers 202) | 400 not `.pgn` or built-in, 403, 404, 409 import running, 413 over 5 MB |
| `GET /openings/explorer?fen=&database_id=` | optional | results and follow-up moves of a position | 400 invalid position, 404 unknown database |

## Search and players

| Method and address | Login | Purpose | Main errors |
|---|---|---|---|
| `GET /search?query=&type=` | optional | full-text search; `type` is `games`, `players`, `users`, `clubs` or `notes` | 400 beyond the 10000th result, 429 |
| `GET /search/suggestions?query=&type=` | no | names while typing | |
| `GET /players/{username}` | no | ratings and number of games | 404 |
| `GET /players/{username}/games` | no | games of a player | 400 beyond the 10000th result |
| `GET /players/{username}/statistics` | no | results, accuracy, game length | |
| `GET /player-path?start_player=&end_player=` | no | shortest chain of who played whom | 400 same name, 404 unknown player |

## Reports

| Method and address | Login | Purpose |
|---|---|---|
| `GET /reports/win-rate-by-opening?player=` | no | R1: win rate per opening (at least 5 games) |
| `GET /reports/rating-history?player=&speed=&interval=` | no | R2: rating over time |
| `GET /reports/game-length?group_by=all\|opening\|player\|speed` | no | R3: average game length |
| `GET /reports/accuracy?player=&group_by=player\|opening\|month` | no | R4: average accuracy |
| `GET /reports/activity?metric=registrations\|notes\|game_views&interval=day\|week\|month` | no | R5: activity over time |
| `GET /reports/community-averages` | no | R6: comments and likes per note, friends per user |
| `GET /reports/activity-by-group?group_by=age\|writer` | no | R7: actions per active user per day |

All reports answer 400 for unknown values or a start date after the end date.
