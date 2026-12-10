import { GAME_PAGE, build_page_hash } from "../navigation.js";
import { format_date, format_player, format_ply, show_value } from "../formatting.js";

function PositionGameFacts({ game, is_open }) {
  return (
    <>
      <span className="game_players">
        {format_player(game.white)} – {format_player(game.black)}
      </span>
      <span className="game_result">{game.result}</span>
      <span className="game_details">
        {format_date(game.played_at)} · {show_value(game.speed)} · {format_ply(game.ply)}{is_open && " · open now"}
      </span>
    </>
  );
}

export default function PositionGameRow({ game, is_open }) {
  if (is_open) {
    return (
      <li>
        <div className="game_row position_game_row open_game" aria-current="true">
          <PositionGameFacts game={game} is_open />
        </div>
      </li>
    );
  }
  return (
    <li>
      <a className="game_row position_game_row" href={build_page_hash(GAME_PAGE, `${game.id}/${game.ply}`)}>
        <PositionGameFacts game={game} is_open={false} />
      </a>
    </li>
  );
}
