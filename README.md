# ChessGraph

A chess analysis and study platform. Set up any position on the board and see which moves were played from it, who went on to win, what Stockfish thinks and which games reached it.

## Features

- **Analysis board:** move statistics, a Stockfish evaluation bar and the games with the same position.
- **Games:** browse, replay and search them, or upload your own PGN files.
- **Social:** notes on games, comments, likes, friends and chess clubs.
- **Statistics:** player pages, rating leaderboards and reports.

## Tech stack

- Python 3.12 and FastAPI (backend)
- React and Vite (frontend)
- MongoDB, Neo4j, Redis, Elasticsearch
- Stockfish 17 and python-chess
- Docker 

## Architecture

```mermaid
flowchart LR
    Browser["Browser (React)"] <-->|REST + JSON| Backend["Backend (FastAPI)"]
    Backend <--> MongoDB[(MongoDB)]
    Backend <--> Neo4j[(Neo4j)]
    Backend <--> Redis[(Redis)]
    Backend <--> Elasticsearch[(Elasticsearch)]
    Backend <--> Stockfish
```

| Database | What it does here |
| --- | --- |
| MongoDB | Main data: users, games, notes, comments, likes, clubs |
| Neo4j | Relationships: friends, club members, the opening graph |
| Redis | Login sessions, cache, leaderboards, rate limits, locks |
| Elasticsearch | Full-text search, events and reports |

## Data model

### MongoDB

```mermaid
erDiagram
    game_databases ||--o{ games : contains
    players }o--o{ games : "plays in"
    users ||--o{ notes : writes
    games ||--o{ notes : has
    notes ||--o{ comments : has
    notes ||--o{ likes : has
    users ||--o{ comments : writes
    users ||--o{ likes : gives
    users ||--o{ clubs : owns

    users {
        string username
        string email
        string password_hash
        string player_username
    }
    games {
        string database_id
        object white
        object black
        string result
        string opening_name
        array moves
        array position_keys
        array evaluations
    }
    players {
        string username
        object ratings
        int games_count
    }
    game_databases {
        string name
        string source
        string status
    }
    notes {
        string game_id
        string author_id
        string text
        string comment_policy
    }
    comments {
        string note_id
        string author_id
        string text
    }
    likes {
        string note_id
        string user_id
    }
    clubs {
        string name
        string visibility
        string owner_id
    }
```

### Neo4j

```mermaid
flowchart LR
    user((User)) ---|"FRIEND, FRIEND_REQUEST"| friend((User))
    user -->|"MEMBER_OF, JOIN_REQUEST, INVITED"| club((Club))
    user -->|PLAYS_AS| player((Player))
    player ---|PLAYED_AGAINST| opponent((Player))
    before((Position)) -->|"MOVE (games, wins, draws)"| after((Position))
```

A position is one node, however it was reached, so different move orders share their statistics.

### Redis

| Keys | Holds |
| --- | --- |
| `session:*` | Logged in users |
| `cache:*` | Ready answers: openings, evaluations, search, reports |
| `leaderboard:rating:*`, `trending:games:*` | Sorted sets for rankings |
| `rate_limit:*` | Attempts per minute |
| `lock:*` | One action at a time |

### Elasticsearch

| Indexes | Used for |
| --- | --- |
| `games`, `players`, `users`, `clubs`, `notes` | Search |
| `player_games` | Player reports |
| `events` | Activity reports |

Every field, index and key is listed in [docs/data-model.md](docs/data-model.md).

## Getting started

You only need Docker Desktop, with at least 8 GB of memory.

1. Start everything:

   ```bash
   docker compose up -d --build
   ```

2. Add demo users, clubs, notes and the events for the reports:

   ```bash
   docker compose run --rm backend python -m app.scripts.seed_demo
   ```

   ```bash
   docker compose run --rm backend python -m app.scripts.seed_events
   ```

3. Optional: import real games. Download `lichess_db_standard_rated_2018-01.pgn.zst` from [database.lichess.org](https://database.lichess.org) into `data/`, then run:

   ```bash
   docker compose run --rm importer
   ```

   This imports 5000 games. For more, see [docs/running.md](docs/running.md).

Then open:

- App: http://localhost:5173
- API documentation (Swagger): http://localhost:8000/docs

Log in as `anna` with the password `chessgraph-demo`. All demo data is generated for testing.

## Tests

```bash
docker compose run --rm --build tests
```

## Project structure

```
backend/app/
├── routers/      API addresses
├── services/     logic and database queries
├── db/           database connections
├── models/       request and response shapes
├── importer/     reading and saving PGN games
└── scripts/      demo data, search reindex
frontend/         React app
mongo/            MongoDB indexes
tests/            smoke tests
docs/             documentation
```

## More documentation

- [Running it in detail](docs/running.md): demo users, importer options, tests
- [Architecture](docs/architecture.md)
- [Data model](docs/data-model.md)
- [API](docs/api.md)
- [Presentation plan](docs/presentation.md)
