import { useEffect, useState } from "react";
import { get_engine_evaluation } from "../api.js";
import { load_while_shown } from "../loading.js";
import FollowUpRow from "./FollowUpRow.jsx";

const EVALUATION_DELAY_MILLISECONDS = 300;
const FAILED_EVALUATION = { status: "failed", centipawns: null, mate_in: null };
const NO_MOVES = [];

function ignore_move() {
  return false;
}

function save_evaluation(set_evaluations, next_fen, evaluation) {
  set_evaluations((previous) => ({ ...previous, [next_fen]: evaluation }));
}

function ask_engine_for_follow_up(next_fen, set_evaluations) {
  return load_while_shown(
    () => get_engine_evaluation(next_fen),
    (answer) => save_evaluation(set_evaluations, next_fen, { status: "ready", centipawns: answer.centipawns, mate_in: answer.mate_in }),
    () => save_evaluation(set_evaluations, next_fen, FAILED_EVALUATION),
  );
}

function ask_engine_after_delay(moves, set_evaluations) {
  set_evaluations({});
  let stop_loading_list = [];
  const timer = setTimeout(() => {
    stop_loading_list = moves.map((move) => ask_engine_for_follow_up(move.next_fen, set_evaluations));
  }, EVALUATION_DELAY_MILLISECONDS);
  return () => {
    clearTimeout(timer);
    stop_loading_list.forEach((stop_loading) => stop_loading());
  };
}

export default function FollowUpList({ explorer, on_play_move }) {
  const [evaluations, set_evaluations] = useState({});
  const moves = explorer.answer === null ? NO_MOVES : explorer.answer.moves;
  const play_move = explorer.is_loading ? ignore_move : on_play_move;
  useEffect(() => ask_engine_after_delay(moves, set_evaluations), [moves]);
  if (moves.length === 0) {
    return null;
  }
  return (
    <section className="follow_ups" aria-label="Follow-up moves" aria-busy={explorer.is_loading}>
      <p className="follow_up_heading"><span>Move</span><span>Games</span><span>White / draw / Black</span><span>Eval</span></p>
      <ol className="follow_up_list">
        {moves.map((move) => (
          <FollowUpRow key={move.san} move={move} evaluation={evaluations[move.next_fen]} on_play_move={play_move} />
        ))}
      </ol>
    </section>
  );
}
