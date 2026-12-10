import { useEffect, useState } from "react";
import { add_move_to_line, find_move_san } from "../analysis_moves.js";
import { get_opening_explorer } from "../api.js";
import { build_positions } from "../chess_positions.js";
import { load_while_shown } from "../loading.js";
import AnalysisBoardArea from "./AnalysisBoardArea.jsx";
import DatabaseSelect from "./DatabaseSelect.jsx";
import FollowUpList from "./FollowUpList.jsx";
import MoveList from "./MoveList.jsx";
import PositionGameList from "./PositionGameList.jsx";

const DEFAULT_DATABASE_ID = "lichess";
const START_LINE = { moves: [], current_ply: 0 };
const START_EXPLORER = { answer: null, error_message: "", is_loading: true };

function load_explorer(fen, database_id, set_explorer) {
  set_explorer((previous) => ({ ...previous, is_loading: true }));
  return load_while_shown(
    () => get_opening_explorer(fen, database_id),
    (answer) => set_explorer({ answer: answer, error_message: "", is_loading: false }),
    (error) => set_explorer({ answer: null, error_message: error.message, is_loading: false }),
  );
}

function play_move_in_line(fen, move, line, set_line) {
  const san = find_move_san(fen, move);
  if (san === null) {
    return false;
  }
  set_line(add_move_to_line(line, san));
  return true;
}

export default function AnalysisBoard() {
  const [database_id, set_database_id] = useState(DEFAULT_DATABASE_ID);
  const [line, set_line] = useState(START_LINE);
  const [explorer, set_explorer] = useState(START_EXPLORER);
  const fens = build_positions(line.moves).fens;
  const fen = fens[line.current_ply];
  const last_ply = fens.length - 1;
  const play_move = (move) => play_move_in_line(fen, move, line, set_line);
  const show_ply = (ply) => set_line({ moves: line.moves, current_ply: ply });

  useEffect(() => load_explorer(fen, database_id, set_explorer), [fen, database_id]);

  return (
    <div className="analysis_layout">
      <AnalysisBoardArea fen={fen} current_ply={line.current_ply} last_ply={last_ply} explorer={explorer} on_move={play_move} on_change_ply={show_ply} />
      <div className="analysis_side">
        <DatabaseSelect database_id={database_id} on_change={set_database_id} />
        <FollowUpList explorer={explorer} on_play_move={play_move} />
        {line.moves.length > 0 && <MoveList moves={line.moves} current_ply={line.current_ply} last_ply={last_ply} on_change_ply={show_ply} />}
        <PositionGameList fen={fen} database_id={database_id} open_game_id={null} />
      </div>
    </div>
  );
}
