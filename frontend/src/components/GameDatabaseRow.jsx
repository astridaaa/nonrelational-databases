import { format_count } from "../formatting.js";
import PgnUploadForm from "./PgnUploadForm.jsx";

const IMPORTING_STATUS = "importing";
const SOURCE_LABELS = {
  lichess: "Lichess",
  masters: "Masters",
  upload: "Uploaded",
};

export default function GameDatabaseRow({ game_database, current_user, on_uploaded }) {
  const is_mine = current_user !== null && game_database.owner_id === current_user.id;
  return (
    <li className="person_row">
      <span className="person_name">
        {game_database.name}
        <span className="person_detail">
          Source: {SOURCE_LABELS[game_database.source]} · {format_count(game_database.games_count, "game", "games")}{is_mine && " · yours"}
        </span>
      </span>
      <span className={`badge status_${game_database.status}`}>{game_database.status}</span>
      {is_mine && <PgnUploadForm database_id={game_database.id} is_importing={game_database.status === IMPORTING_STATUS} on_uploaded={on_uploaded} />}
    </li>
  );
}
