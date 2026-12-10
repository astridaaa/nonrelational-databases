import { useEffect, useState } from "react";
import { get_game } from "../api.js";
import { build_positions } from "../chess_positions.js";
import GameHeader from "../components/GameHeader.jsx";
import GameViewer from "../components/GameViewer.jsx";
import NoteList from "../components/NoteList.jsx";
import PageMessage from "../components/PageMessage.jsx";
import PositionGameList from "../components/PositionGameList.jsx";
import { load_while_shown } from "../loading.js";

const NOT_FOUND_STATUS = 404;
const pending_game_requests = new Map();

function request_game_once(game_id) {
  if (!pending_game_requests.has(game_id)) {
    const request = get_game(game_id).finally(() => pending_game_requests.delete(game_id));
    pending_game_requests.set(game_id, request);
  }
  return pending_game_requests.get(game_id);
}

function read_game_address(parameter) {
  const parts = parameter.split("/");
  const ply = Number(parts[1]);
  const start_ply = Number.isInteger(ply) && ply > 0 ? ply : 0;
  return { game_id: parts[0], start_ply: start_ply };
}

function load_game(address, set_loaded, set_current_ply, set_error) {
  if (!address.game_id) {
    return undefined;
  }
  function show_game(game) {
    const positions = build_positions(game.moves);
    set_loaded({ game: game, positions: positions });
    set_current_ply(Math.min(address.start_ply, positions.fens.length - 1));
  }
  return load_while_shown(() => request_game_once(address.game_id), show_game, set_error);
}

function choose_message(game_id, error, loaded) {
  if (!game_id || (error && error.status === NOT_FOUND_STATUS)) {
    return <PageMessage text="Game not found" is_error><a href="#/games">Back to the games</a></PageMessage>;
  }
  if (error) {
    return <PageMessage text={error.message} is_error />;
  }
  if (loaded === null) {
    return <PageMessage text="Loading..." />;
  }
  return null;
}

function show_board_area() {
  document.getElementById("board_area").scrollIntoView({ behavior: "smooth", block: "start" });
}

export default function GamePage({ parameter, current_user }) {
  const [loaded, set_loaded] = useState(null);
  const [error, set_error] = useState(null);
  const [current_ply, set_current_ply] = useState(0);
  const address = read_game_address(parameter);
  const message = choose_message(address.game_id, error, loaded);

  useEffect(() => load_game(read_game_address(parameter), set_loaded, set_current_ply, set_error), [parameter]);

  function show_ply(ply) {
    set_current_ply(ply);
    show_board_area();
  }

  if (message) {
    return message;
  }
  return (
    <main className="page game_page">
      <GameHeader game={loaded.game} />
      <GameViewer game={loaded.game} positions={loaded.positions} current_ply={current_ply} on_change_ply={set_current_ply} />
      <PositionGameList fen={loaded.positions.fens[current_ply]} database_id={loaded.game.database_id} open_game_id={loaded.game.id} />
      <NoteList game_id={loaded.game.id} current_user={current_user} current_ply={current_ply} on_show_ply={show_ply} />
    </main>
  );
}
