import { useEffect, useState } from "react";
import { list_position_games } from "../api.js";
import { load_into_state } from "../loading.js";
import CardSection from "./CardSection.jsx";
import PageButtons from "./PageButtons.jsx";
import PositionGameRow from "./PositionGameRow.jsx";

const POSITION_GAMES_PAGE_SIZE = 10;

function PositionGameArea({ games, open_game_id, on_change_page }) {
  if (games === null) {
    return <p className="muted">Loading...</p>;
  }
  if (games.total === 0) {
    return <p className="muted">No game in this database reached this position.</p>;
  }
  return (
    <>
      <ul className="game_list">
        {games.items.map((game) => <PositionGameRow key={game.id} game={game} is_open={game.id === open_game_id} />)}
      </ul>
      <PageButtons page={games.page} page_size={games.page_size} total={games.total} on_change={on_change_page} />
    </>
  );
}

export default function PositionGameList({ fen, database_id, open_game_id }) {
  const position_name = `${database_id} ${fen}`;
  const [chosen_page, set_chosen_page] = useState({ position_name: position_name, page: 1 });
  const [games, set_games] = useState(null);
  const [error_message, set_error_message] = useState("");
  const page = chosen_page.position_name === position_name ? chosen_page.page : 1;
  const change_page = (new_page) => set_chosen_page({ position_name: position_name, page: new_page });

  useEffect(() => load_into_state(() => list_position_games(fen, database_id, page, POSITION_GAMES_PAGE_SIZE), set_games, set_error_message), [fen, database_id, page]);

  return (
    <CardSection title="Games with this position" count={games ? games.total : undefined} error_message={error_message}>
      {!error_message && <PositionGameArea games={games} open_game_id={open_game_id} on_change_page={change_page} />}
    </CardSection>
  );
}
