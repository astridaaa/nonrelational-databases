import { PLAYER_PAGE, build_page_hash } from "../navigation.js";

function format_games(games) {
  return games === 1 ? "1 game" : `${games} games`;
}

export default function PlayerPathChain({ path }) {
  if (path.players.length === 0) {
    return <p className="muted" role="status">{path.message}</p>;
  }
  return (
    <ol className="player_path_chain">
      {path.players.map((player, index) => (
        <li key={player}>
          {index > 0 && <span className="muted">— {format_games(path.steps[index - 1].games)} — </span>}
          <a href={build_page_hash(PLAYER_PAGE, player)}>{player}</a>
        </li>
      ))}
    </ol>
  );
}
