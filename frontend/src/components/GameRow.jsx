import { build_page_hash, GAME_PAGE } from "../navigation.js";
import { count_moves, format_date, format_opening, format_player, show_value } from "../formatting.js";

export default function GameRow({ game, extra }) {
  return (
    <li>
      <a className="game_row" href={build_page_hash(GAME_PAGE, game.id)}>
        <span className="game_players">
          {format_player(game.white)} – {format_player(game.black)}
        </span>
        <span className="game_result">{game.result}</span>
        <span className="game_opening">{format_opening(game)}</span>
        <span className="game_details">
          {format_date(game.played_at)} · {show_value(game.speed)} · {count_moves(game.ply_count)} moves{extra && ` · ${extra}`}
        </span>
      </a>
    </li>
  );
}
