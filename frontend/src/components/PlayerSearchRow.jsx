import { SPEED_NAMES, format_count } from "../formatting.js";
import HighlightedText from "./HighlightedText.jsx";

function format_ratings(ratings) {
  const parts = SPEED_NAMES.filter((speed) => ratings[speed] !== undefined).map((speed) => `${speed} ${ratings[speed]}`);
  return parts.length > 0 ? parts.join(" · ") : "no rating";
}

export default function PlayerSearchRow({ player }) {
  return (
    <li className="search_row">
      <strong><HighlightedText text={player.username} highlights={player.highlights} field_name="username" /></strong>
      <span className="search_detail">
        {format_ratings(player.ratings)} · {format_count(player.games_count, "game", "games")}
      </span>
    </li>
  );
}
