import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { get_accuracy_report } from "../api.js";
import { AXIS_LINE, AXIS_TICK, BAR_CORNERS, BAR_MAX_WIDTH, CHART_COLOR, CHART_HEIGHT, CHART_MARGIN, GRID_COLOR } from "../chart_settings.js";
import { format_count } from "../formatting.js";
import { load_into_state } from "../loading.js";
import CardSection from "./CardSection.jsx";

const ACCURACY_RANGE = [0, 100];

function format_accuracy_tooltip(value, name, entry) {
  return [`${value} (${format_count(entry.payload.games, "game", "games")})`, "Average accuracy"];
}

function AccuracyBars({ months }) {
  if (months === null) {
    return <p className="muted">Loading...</p>;
  }
  if (months.length === 0) {
    return <p className="muted">No games with an accuracy.</p>;
  }
  return (
    <ResponsiveContainer width="100%" height={CHART_HEIGHT}>
      <BarChart data={months} margin={CHART_MARGIN}>
        <CartesianGrid stroke={GRID_COLOR} vertical={false} />
        <XAxis dataKey="group" tick={AXIS_TICK} axisLine={AXIS_LINE} tickLine={false} />
        <YAxis domain={ACCURACY_RANGE} tick={AXIS_TICK} axisLine={false} tickLine={false} width={48} />
        <Tooltip formatter={format_accuracy_tooltip} cursor={{ fill: GRID_COLOR }} />
        <Bar dataKey="average_accuracy" fill={CHART_COLOR} radius={BAR_CORNERS} maxBarSize={BAR_MAX_WIDTH} isAnimationActive={false} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export default function AccuracyByMonthChart({ username }) {
  const [report, set_report] = useState(null);
  const [error_message, set_error_message] = useState("");

  useEffect(() => load_into_state(() => get_accuracy_report(username, "month"), set_report, set_error_message), [username]);

  return (
    <CardSection title="Average accuracy per month" error_message={error_message}>
      {!error_message && <AccuracyBars months={report && report.items} />}
    </CardSection>
  );
}
