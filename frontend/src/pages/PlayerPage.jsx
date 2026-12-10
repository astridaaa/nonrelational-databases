import { useEffect, useState } from "react";
import { get_player } from "../api.js";
import AccuracyByMonthChart from "../components/AccuracyByMonthChart.jsx";
import OpeningWinRates from "../components/OpeningWinRates.jsx";
import PageMessage from "../components/PageMessage.jsx";
import PlayerGameList from "../components/PlayerGameList.jsx";
import PlayerOverview from "../components/PlayerOverview.jsx";
import PlayerPath from "../components/PlayerPath.jsx";
import RatingHistoryChart from "../components/RatingHistoryChart.jsx";
import { SPEED_NAMES } from "../formatting.js";
import { load_while_shown } from "../loading.js";

const NOT_FOUND_STATUS = 404;
const DEFAULT_SPEED = "blitz";

function load_player(parameter, set_player, set_error) {
  if (!parameter) {
    return undefined;
  }
  return load_while_shown(() => get_player(parameter), set_player, set_error);
}

function choose_message(parameter, error, player) {
  if (!parameter || (error && error.status === NOT_FOUND_STATUS)) {
    return <PageMessage text="Player not found" is_error><a href="#/search">Back to the search</a></PageMessage>;
  }
  if (error) {
    return <PageMessage text={error.message} is_error />;
  }
  if (player === null) {
    return <PageMessage text="Loading..." />;
  }
  return null;
}

function find_first_rated_speed(ratings) {
  const rated_speeds = SPEED_NAMES.filter((speed) => ratings[speed] !== undefined);
  return rated_speeds.length > 0 ? rated_speeds[0] : DEFAULT_SPEED;
}

export default function PlayerPage({ parameter }) {
  const [player, set_player] = useState(null);
  const [error, set_error] = useState(null);
  const message = choose_message(parameter, error, player);

  useEffect(() => load_player(parameter, set_player, set_error), [parameter]);

  if (message) {
    return message;
  }
  return (
    <main className="page player_page">
      <h1>{player.username}</h1>
      <PlayerOverview player={player} />
      <div className="player_charts">
        <RatingHistoryChart username={player.username} first_speed={find_first_rated_speed(player.ratings)} />
        <AccuracyByMonthChart username={player.username} />
      </div>
      <OpeningWinRates username={player.username} />
      <PlayerPath username={player.username} />
      <PlayerGameList username={player.username} />
    </main>
  );
}
