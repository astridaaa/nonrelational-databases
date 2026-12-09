import { useEffect, useState } from "react";
import { get_engine_evaluation } from "../api.js";
import { read_side_to_move } from "../chess_positions.js";
import { load_while_shown } from "../loading.js";
import EvaluationBar from "./EvaluationBar.jsx";

const EVALUATION_DELAY_MILLISECONDS = 300;
const LOADING_EVALUATION = { status: "loading", centipawns: null, mate_in: null };
const FAILED_EVALUATION = { status: "failed", centipawns: null, mate_in: null };

function ask_engine_after_delay(fen, set_evaluation) {
  set_evaluation(LOADING_EVALUATION);
  let stop_loading = () => null;
  const timer = setTimeout(() => {
    stop_loading = load_while_shown(
      () => get_engine_evaluation(fen),
      (answer) => set_evaluation({ status: "ready", centipawns: answer.centipawns, mate_in: answer.mate_in }),
      () => set_evaluation(FAILED_EVALUATION),
    );
  }, EVALUATION_DELAY_MILLISECONDS);
  return () => {
    clearTimeout(timer);
    stop_loading();
  };
}

export default function PositionEvaluation({ fen }) {
  const [evaluation, set_evaluation] = useState(LOADING_EVALUATION);
  useEffect(() => ask_engine_after_delay(fen, set_evaluation), [fen]);
  return (
    <EvaluationBar
      status={evaluation.status}
      centipawns={evaluation.centipawns}
      mate_in={evaluation.mate_in}
      side_to_move={read_side_to_move(fen)}
    />
  );
}
