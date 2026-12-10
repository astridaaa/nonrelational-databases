import GameRow from "./GameRow.jsx";
import MatchedFields from "./MatchedFields.jsx";

export default function GameSearchRow({ game }) {
  return (
    <li className="search_game">
      <ul className="game_list">
        <GameRow game={game} />
      </ul>
      <MatchedFields highlights={game.highlights} />
    </li>
  );
}
