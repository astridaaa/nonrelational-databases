import { useEffect, useState } from "react";
import BoardControls from "./BoardControls.jsx";
import GameBoard from "./GameBoard.jsx";
import MoveList from "./MoveList.jsx";
import PositionEvaluation from "./PositionEvaluation.jsx";

const TYPING_TAGS = ["INPUT", "TEXTAREA", "SELECT"];

function find_ply_for_key(key, current_ply, last_ply) {
  if (key === "ArrowLeft") {
    return Math.max(0, current_ply - 1);
  }
  if (key === "ArrowRight") {
    return Math.min(last_ply, current_ply + 1);
  }
  if (key === "Home") {
    return 0;
  }
  if (key === "End") {
    return last_ply;
  }
  return null;
}

function listen_to_step_keys(current_ply, last_ply, on_change_ply) {
  function handle_key_down(event) {
    const ply = find_ply_for_key(event.key, current_ply, last_ply);
    if (ply === null || TYPING_TAGS.includes(event.target.tagName) || event.target.isContentEditable) {
      return;
    }
    event.preventDefault();
    on_change_ply(ply);
  }
  window.addEventListener("keydown", handle_key_down);
  return () => window.removeEventListener("keydown", handle_key_down);
}

export default function GameViewer({ game, positions, current_ply, on_change_ply }) {
  const [is_flipped, set_is_flipped] = useState(false);
  const last_ply = positions.fens.length - 1;
  const fen = positions.fens[current_ply];

  useEffect(() => listen_to_step_keys(current_ply, last_ply, on_change_ply), [current_ply, last_ply, on_change_ply]);

  return (
    <div className="game_viewer">
      <div className="board_area" id="board_area">
        {positions.illegal_ply && <p className="error">This game contains an illegal move at half-move {positions.illegal_ply}</p>}
        <div className="board_with_evaluation">
          <PositionEvaluation fen={fen} />
          <GameBoard fen={fen} is_flipped={is_flipped} />
        </div>
        <BoardControls current_ply={current_ply} last_ply={last_ply} on_change_ply={on_change_ply} on_flip={() => set_is_flipped(!is_flipped)} />
      </div>
      <MoveList moves={game.moves} current_ply={current_ply} last_ply={last_ply} on_change_ply={on_change_ply} />
    </div>
  );
}
