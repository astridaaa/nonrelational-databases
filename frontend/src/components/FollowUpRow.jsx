import { read_side_to_move } from "../chess_positions.js";
import { format_evaluation } from "./EvaluationBar.jsx";
import ResultBar from "./ResultBar.jsx";

const LOADING_EVALUATION = { status: "loading", centipawns: null, mate_in: null };

export default function FollowUpRow({ move, evaluation, on_play_move }) {
  const shown = evaluation || LOADING_EVALUATION;
  const evaluation_text = format_evaluation(shown.status, shown.centipawns, shown.mate_in, read_side_to_move(move.next_fen));
  return (
    <li>
      <button type="button" className="follow_up" title={`Play ${move.san}`} onClick={() => on_play_move(move.san)}>
        <span className="follow_up_san">{move.san}</span>
        <span className="follow_up_games">{move.games}</span>
        <ResultBar counts={move} games={move.games} />
        <span className="follow_up_evaluation">{evaluation_text}</span>
      </button>
    </li>
  );
}
