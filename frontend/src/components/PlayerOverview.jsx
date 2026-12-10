import { useEffect, useState } from "react";
import { get_player_statistics } from "../api.js";
import { MISSING_VALUE, SPEED_NAMES, show_value } from "../formatting.js";
import { load_into_state } from "../loading.js";
import CardSection from "./CardSection.jsx";

function format_average_moves(average_moves) {
  return average_moves === null ? MISSING_VALUE : `${average_moves} moves`;
}

function build_player_facts(player, statistics) {
  return [
    ["Imported games", player.games_count],
    ["Wins", statistics.wins],
    ["Draws", statistics.draws],
    ["Losses", statistics.losses],
    ["Average accuracy", show_value(statistics.average_accuracy)],
    ["Average length", format_average_moves(statistics.average_moves)],
  ];
}

function SpeedTable({ ratings, games_by_speed }) {
  return (
    <table className="stats_table">
      <thead>
        <tr><th>Speed</th><th className="number_cell">Rating</th><th className="number_cell">Games</th></tr>
      </thead>
      <tbody>
        {SPEED_NAMES.map((speed) => (
          <tr key={speed}>
            <td>{speed}</td>
            <td className="number_cell">{show_value(ratings[speed])}</td>
            <td className="number_cell">{games_by_speed[speed] || 0}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function PlayerFacts({ player, statistics }) {
  return (
    <dl className="game_facts">
      {build_player_facts(player, statistics).map((fact) => (
        <div key={fact[0]} className="game_fact">
          <dt>{fact[0]}</dt>
          <dd>{fact[1]}</dd>
        </div>
      ))}
    </dl>
  );
}

export default function PlayerOverview({ player }) {
  const [statistics, set_statistics] = useState(null);
  const [error_message, set_error_message] = useState("");

  useEffect(() => load_into_state(() => get_player_statistics(player.username), set_statistics, set_error_message), [player.username]);

  return (
    <CardSection title="Overview" error_message={error_message}>
      {!error_message && statistics === null && <p className="muted">Loading...</p>}
      {statistics && <PlayerFacts player={player} statistics={statistics} />}
      {statistics && <SpeedTable ratings={player.ratings} games_by_speed={statistics.games_by_speed} />}
    </CardSection>
  );
}
