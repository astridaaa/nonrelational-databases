import { useEffect, useState } from "react";
import { get_win_rate_by_opening } from "../api.js";
import { load_into_state } from "../loading.js";
import CardSection from "./CardSection.jsx";

function OpeningRow({ opening }) {
  return (
    <tr>
      <td>{opening.opening_name}</td>
      <td className="number_cell">{opening.games}</td>
      <td className="number_cell">{opening.wins}</td>
      <td className="number_cell">{opening.draws}</td>
      <td className="number_cell">{opening.losses}</td>
      <td className="number_cell">{opening.win_rate}%</td>
    </tr>
  );
}

function OpeningTable({ report }) {
  if (report === null) {
    return <p className="muted">Loading...</p>;
  }
  if (report.items.length === 0) {
    return <p className="muted">No opening has {report.min_games} or more games.</p>;
  }
  return (
    <table className="stats_table">
      <thead>
        <tr>
          <th>Opening</th><th className="number_cell">Games</th><th className="number_cell">Wins</th>
          <th className="number_cell">Draws</th><th className="number_cell">Losses</th><th className="number_cell">Win rate</th>
        </tr>
      </thead>
      <tbody>
        {report.items.map((opening) => <OpeningRow key={opening.opening_name} opening={opening} />)}
      </tbody>
    </table>
  );
}

export default function OpeningWinRates({ username }) {
  const [report, set_report] = useState(null);
  const [error_message, set_error_message] = useState("");

  useEffect(() => load_into_state(() => get_win_rate_by_opening(username), set_report, set_error_message), [username]);

  return (
    <CardSection title="Win rate per opening" error_message={error_message}>
      {!error_message && <OpeningTable report={report} />}
    </CardSection>
  );
}
