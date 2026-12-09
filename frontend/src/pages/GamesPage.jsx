import { useEffect, useState } from "react";
import { list_games } from "../api.js";
import GameRow from "../components/GameRow.jsx";
import PageButtons from "../components/PageButtons.jsx";
import PageMessage from "../components/PageMessage.jsx";
import { load_while_shown } from "../loading.js";

const GAMES_PAGE_SIZE = 20;

export default function GamesPage() {
  const [page, set_page] = useState(1);
  const [games, set_games] = useState(null);
  const [error_message, set_error_message] = useState("");

  useEffect(() => load_while_shown(() => list_games(page, GAMES_PAGE_SIZE), set_games, (error) => set_error_message(error.message)), [page]);

  if (error_message) {
    return <PageMessage text={error_message} is_error />;
  }
  if (games === null) {
    return <PageMessage text="Loading..." />;
  }
  return (
    <main className="page">
      <h1>Games</h1>
      {games.items.length === 0 && <p className="muted">There are no games yet.</p>}
      <ul className="game_list">
        {games.items.map((game) => <GameRow key={game.id} game={game} />)}
      </ul>
      <PageButtons page={games.page} page_size={games.page_size} total={games.total} on_change={set_page} />
    </main>
  );
}
