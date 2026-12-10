import { format_count } from "../formatting.js";
import ResultBar from "./ResultBar.jsx";

const OPENING_GRAPH_PLIES = 40;

function choose_no_games_text(current_ply) {
  if (current_ply >= OPENING_GRAPH_PLIES) {
    return "No games here: the opening graph covers only the first 20 moves.";
  }
  return "No games in this database reached this position.";
}

export default function ExplorerSummary({ explorer, current_ply }) {
  if (explorer.error_message) {
    return <p className="error" role="alert">Opening explorer: {explorer.error_message}</p>;
  }
  if (explorer.answer === null) {
    return <p className="muted explorer_summary">Loading games...</p>;
  }
  if (explorer.answer.total_games === 0) {
    return <p className="muted explorer_summary">{choose_no_games_text(current_ply)}</p>;
  }
  return (
    <div className="explorer_summary" aria-busy={explorer.is_loading}>
      <p className="explorer_total">{format_count(explorer.answer.total_games, "game", "games")}</p>
      <ResultBar counts={explorer.answer} games={explorer.answer.total_games} />
    </div>
  );
}
