const CENTIPAWNS_PER_PAWN = 100;
const EVALUATION_CAP_CENTIPAWNS = 1000;
const CURVE_STEEPNESS = 0.004;
const SMALLEST_SHOWN_CENTIPAWNS = 5;

function find_white_percent(status, centipawns, mate_in, side_to_move) {
  if (status !== "ready") {
    return 50;
  }
  if (mate_in === 0) {
    return side_to_move === "b" ? 100 : 0;
  }
  if (mate_in !== null) {
    return mate_in > 0 ? 100 : 0;
  }
  const capped = Math.max(-EVALUATION_CAP_CENTIPAWNS, Math.min(EVALUATION_CAP_CENTIPAWNS, centipawns));
  return 50 + 50 * (2 / (1 + Math.exp(-CURVE_STEEPNESS * capped)) - 1);
}

function format_centipawns(centipawns) {
  if (Math.abs(centipawns) < SMALLEST_SHOWN_CENTIPAWNS) {
    return "0.0";
  }
  const pawns = (centipawns / CENTIPAWNS_PER_PAWN).toFixed(1);
  return centipawns > 0 ? `+${pawns}` : pawns;
}

export function format_evaluation(status, centipawns, mate_in, side_to_move) {
  if (status === "loading") {
    return "...";
  }
  if (status === "failed") {
    return "n/a";
  }
  if (mate_in === 0) {
    return side_to_move === "b" ? "1-0" : "0-1";
  }
  if (mate_in !== null) {
    return `#${mate_in}`;
  }
  return format_centipawns(centipawns);
}

export default function EvaluationBar({ status, centipawns, mate_in, side_to_move }) {
  const text = format_evaluation(status, centipawns, mate_in, side_to_move);
  const white_percent = find_white_percent(status, centipawns, mate_in, side_to_move);
  return (
    <div className={`evaluation_bar evaluation_${status}`} role="img" aria-label={`Evaluation ${text}`} title={`Evaluation ${text}`}>
      <div className="evaluation_white" style={{ height: `${white_percent}%` }} />
      <span className="evaluation_text">{text}</span>
    </div>
  );
}
