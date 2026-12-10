import { useEffect, useState } from "react";
import { list_player_games } from "../api.js";
import { load_into_state } from "../loading.js";
import CardSection from "./CardSection.jsx";
import GameRow from "./GameRow.jsx";
import PageButtons from "./PageButtons.jsx";

const PLAYER_GAMES_PAGE_SIZE = 10;

function GameListArea({ games, on_change_page }) {
  if (games === null) {
    return <p className="muted">Loading...</p>;
  }
  if (games.total === 0) {
    return <p className="muted">No imported games.</p>;
  }
  return (
    <>
      <ul className="game_list">
        {games.items.map((game) => <GameRow key={game.id} game={game} />)}
      </ul>
      <PageButtons page={games.page} page_size={games.page_size} total={games.total} on_change={on_change_page} />
    </>
  );
}

export default function PlayerGameList({ username }) {
  const [page, set_page] = useState(1);
  const [games, set_games] = useState(null);
  const [error_message, set_error_message] = useState("");

  useEffect(() => load_into_state(() => list_player_games(username, page, PLAYER_GAMES_PAGE_SIZE), set_games, set_error_message), [username, page]);

  return (
    <CardSection title="Games" count={games ? games.total : undefined} error_message={error_message}>
      {!error_message && <GameListArea games={games} on_change_page={set_page} />}
    </CardSection>
  );
}
