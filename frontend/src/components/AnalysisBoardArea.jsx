import { useState } from "react";
import AnalysisChessboard from "./AnalysisChessboard.jsx";
import BoardControls from "./BoardControls.jsx";
import ExplorerSummary from "./ExplorerSummary.jsx";
import PositionEvaluation from "./PositionEvaluation.jsx";

export default function AnalysisBoardArea({ fen, current_ply, last_ply, explorer, on_move, on_change_ply }) {
  const [is_flipped, set_is_flipped] = useState(false);
  return (
    <div className="board_area" id="board_area">
      <div className="board_with_evaluation">
        <PositionEvaluation fen={fen} />
        <AnalysisChessboard fen={fen} is_flipped={is_flipped} on_move={on_move} />
      </div>
      <BoardControls current_ply={current_ply} last_ply={last_ply} on_change_ply={on_change_ply} on_flip={() => set_is_flipped(!is_flipped)} />
      <ExplorerSummary explorer={explorer} current_ply={current_ply} />
    </div>
  );
}
