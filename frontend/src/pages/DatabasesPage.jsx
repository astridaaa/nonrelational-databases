import { useEffect, useState } from "react";
import { list_game_databases } from "../api.js";
import CardSection from "../components/CardSection.jsx";
import CreateDatabaseForm from "../components/CreateDatabaseForm.jsx";
import GameDatabaseRow from "../components/GameDatabaseRow.jsx";
import { load_into_state } from "../loading.js";

const IMPORTING_STATUS = "importing";
const RELOAD_MILLISECONDS = 3000;

function load_game_databases(set_game_databases, set_error_message) {
  const send_request = () => list_game_databases().then((answer) => answer.items);
  return load_into_state(send_request, set_game_databases, set_error_message);
}

function reload_while_importing(is_importing, reload) {
  if (!is_importing) {
    return undefined;
  }
  const timer = setInterval(reload, RELOAD_MILLISECONDS);
  return () => clearInterval(timer);
}

function GameDatabaseList({ game_databases, current_user, on_uploaded }) {
  return (
    <ul className="item_list">
      {game_databases.map((game_database) => (
        <GameDatabaseRow key={game_database.id} game_database={game_database} current_user={current_user} on_uploaded={on_uploaded} />
      ))}
    </ul>
  );
}

export default function DatabasesPage({ current_user }) {
  const [game_databases, set_game_databases] = useState(null);
  const [error_message, set_error_message] = useState("");
  const [reload_count, set_reload_count] = useState(0);
  const reload = () => set_reload_count((count) => count + 1);
  const is_importing = (game_databases || []).some((game_database) => game_database.status === IMPORTING_STATUS);

  useEffect(() => load_game_databases(set_game_databases, set_error_message), [reload_count]);
  useEffect(() => reload_while_importing(is_importing, reload), [is_importing]);

  return (
    <main className="page databases_page">
      <h1>Game databases</h1>
      {current_user ? <CreateDatabaseForm on_created={reload} /> : <p className="muted"><a href="#/login">Log in</a> to create your own database and upload games.</p>}
      <CardSection title="All databases" error_message={error_message}>
        {game_databases === null && !error_message && <p className="muted">Loading...</p>}
        <p className="muted">Choose a database on the analysis board to explore its games. Uploaded files must be .pgn, at most 5 MB, and only the first 2000 games are read. Games without a result, with an illegal move or shorter than 10 half-moves are skipped.</p>
        <GameDatabaseList game_databases={game_databases || []} current_user={current_user} on_uploaded={reload} />
      </CardSection>
    </main>
  );
}
