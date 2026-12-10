import { useEffect, useState } from "react";
import { get_accuracy_report } from "../api.js";
import { format_count } from "../formatting.js";
import { load_into_state } from "../loading.js";
import CardSection from "./CardSection.jsx";
import ReportBars from "./ReportBars.jsx";

function format_game_detail(row) {
  return format_count(row.games, "game", "games");
}

export default function OpeningAccuracyChart() {
  const [report, set_report] = useState(null);
  const [error_message, set_error_message] = useState("");

  useEffect(() => load_into_state(() => get_accuracy_report(null, "opening"), set_report, set_error_message), []);

  return (
    <CardSection title="Average accuracy in the most played openings" error_message={error_message}>
      {!error_message && (
        <ReportBars rows={report && report.items} value_key="average_accuracy" value_label="Average accuracy" format_detail={format_game_detail} empty_text="No games with an accuracy." />
      )}
    </CardSection>
  );
}
