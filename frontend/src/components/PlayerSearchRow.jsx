import { SPEED_NAMES, format_count } from "../formatting.js";
import { PLAYER_PAGE, build_page_hash } from "../navigation.js";
import HighlightedText from "./HighlightedText.jsx";

function format_ratings(ratings) {
  const parts = SPEED_NAMES.filter((speed) => ratings[speed] !== undefined).map((speed) => `${speed} ${ratings[speed]}`);
  return parts.length > 0 ? parts.join(" · ") : "no rating";
}

export default function PlayerSearchRow({ player }) {
  return (
    <li className="search_row">
      <a className="player_name" href={build_page_hash(PLAYER_PAGE, player.username)}>
        <HighlightedText text={player.username} highlights={player.highlights} field_name="username" />
      </a>
      <span className="search_detail">
        {format_ratings(player.ratings)} · {format_count(player.games_count, "game", "games")}
      </span>
    </li>
  );
}
