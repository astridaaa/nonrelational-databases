import { useEffect, useState } from "react";
import { get_game_length_report } from "../api.js";
import { format_count } from "../formatting.js";
import { load_into_state } from "../loading.js";
import CardSection from "./CardSection.jsx";
import ChoiceSelect from "./ChoiceSelect.jsx";
import ReportBars from "./ReportBars.jsx";

const GROUP_CHOICES = [
  { value: "speed", label: "Speed" },
  { value: "opening", label: "Opening" },
  { value: "player", label: "Player" },
  { value: "all", label: "All games" },
];

function format_game_detail(row) {
  return format_count(row.games, "game", "games");
}

export default function GameLengthChart() {
  const [group_by, set_group_by] = useState("speed");
  const [report, set_report] = useState(null);
  const [error_message, set_error_message] = useState("");
  const is_current = report !== null && report.group_by === group_by;

  useEffect(() => load_into_state(() => get_game_length_report(group_by), set_report, set_error_message), [group_by]);

  return (
    <CardSection title="Average game length in moves" error_message={error_message}>
      <div className="chart_controls">
        <ChoiceSelect label="Group by" value={group_by} choices={GROUP_CHOICES} on_change={set_group_by} />
      </div>
      {!error_message && (
        <ReportBars rows={is_current ? report.items : null} value_key="average_moves" value_label="Average moves" format_detail={format_game_detail} empty_text="No games yet." />
      )}
    </CardSection>
  );
}
