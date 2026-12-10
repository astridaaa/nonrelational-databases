db.users.createIndex({ username: 1 }, { unique: true });
db.users.createIndex({ email: 1 }, { unique: true });

db.players.createIndex({ "ratings.bullet": -1 });
db.players.createIndex({ "ratings.blitz": -1 });
db.players.createIndex({ "ratings.rapid": -1 });
db.players.createIndex({ "ratings.classical": -1 });

db.games.createIndex({ database_id: 1, played_at: -1, _id: -1 });
db.games.createIndex({ played_at: -1, _id: -1 });
db.games.createIndex({ database_id: 1, position_keys: 1, played_at: -1, _id: -1 });
db.games.createIndex({ eco_code: 1 });
db.games.createIndex({ "white.username": 1 });
db.games.createIndex({ "black.username": 1 });
db.games.createIndex({ speed: 1 });

db.notes.createIndex({ game_id: 1, created_at: -1, _id: -1 });
db.notes.createIndex({ author_id: 1, created_at: -1, _id: -1 });

db.comments.createIndex({ note_id: 1, created_at: 1, _id: 1 });
db.comments.createIndex({ author_id: 1, created_at: -1, _id: -1 });

db.likes.createIndex({ note_id: 1, user_id: 1 }, { unique: true });
db.likes.createIndex({ user_id: 1, created_at: -1, _id: -1 });

db.clubs.createIndex({ visibility: 1, created_at: -1, _id: -1 });
