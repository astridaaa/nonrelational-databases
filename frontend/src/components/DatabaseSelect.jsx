import { useEffect, useState } from "react";
import { list_game_databases } from "../api.js";
import { format_count } from "../formatting.js";
import { load_into_state } from "../loading.js";

const READY_STATUS = "ready";

function format_database_option(game_database) {
  const games = format_count(game_database.games_count, "game", "games");
  if (game_database.status === READY_STATUS) {
    return `${game_database.name} (${games})`;
  }
  return `${game_database.name} (${games}, ${game_database.status})`;
}

function load_game_databases(set_game_databases, set_error_message) {
  const send_request = () => list_game_databases().then((answer) => answer.items);
  return load_into_state(send_request, set_game_databases, set_error_message);
}

function choose_first_when_missing(game_databases, database_id, any_label, on_change) {
  if (any_label || game_databases.length === 0) {
    return;
  }
  const is_listed = game_databases.some((game_database) => game_database.id === database_id);
  if (!is_listed) {
    on_change(game_databases[0].id);
  }
}

export default function DatabaseSelect({ database_id, on_change, any_label }) {
  const [game_databases, set_game_databases] = useState([]);
  const [error_message, set_error_message] = useState("");
  useEffect(() => load_game_databases(set_game_databases, set_error_message), []);
  useEffect(() => choose_first_when_missing(game_databases, database_id, any_label, on_change), [game_databases, database_id, any_label, on_change]);
  return (
    <div className="database_select">
      <label className="inline_field">
        Game database
        <select value={database_id} onChange={(event) => on_change(event.target.value)}>
          {any_label && <option value="">{any_label}</option>}
          {game_databases.map((game_database) => (
            <option key={game_database.id} value={game_database.id}>{format_database_option(game_database)}</option>
          ))}
        </select>
      </label>
      {error_message && <p className="error" role="alert">{error_message}</p>}
    </div>
  );
}
