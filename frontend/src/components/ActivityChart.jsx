import { useEffect, useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { get_activity_report } from "../api.js";
import { ACTIVE_LINE_DOT, AXIS_LINE, AXIS_TICK, CHART_COLOR, CHART_HEIGHT, CHART_MARGIN, GRID_COLOR } from "../chart_settings.js";
import { load_into_state } from "../loading.js";
import CardSection from "./CardSection.jsx";
import ChoiceSelect from "./ChoiceSelect.jsx";
import IntervalSelect from "./IntervalSelect.jsx";

const METRIC_CHOICES = [
  { value: "registrations", label: "Registrations" },
  { value: "notes", label: "Notes" },
  { value: "game_views", label: "Game views" },
];

function ActivityLine({ points }) {
  if (points === null) {
    return <p className="muted">Loading...</p>;
  }
  return (
    <ResponsiveContainer width="100%" height={CHART_HEIGHT}>
      <LineChart data={points} margin={CHART_MARGIN}>
        <CartesianGrid stroke={GRID_COLOR} vertical={false} />
        <XAxis dataKey="period_start" tick={AXIS_TICK} axisLine={AXIS_LINE} tickLine={false} />
        <YAxis allowDecimals={false} tick={AXIS_TICK} axisLine={false} tickLine={false} width={48} />
        <Tooltip />
        <Line type="linear" dataKey="count" name="Count" stroke={CHART_COLOR} strokeWidth={2} dot={false} activeDot={ACTIVE_LINE_DOT} isAnimationActive={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}

export default function ActivityChart() {
  const [metric, set_metric] = useState("registrations");
  const [interval, set_interval] = useState("day");
  const [report, set_report] = useState(null);
  const [error_message, set_error_message] = useState("");
  const is_current = report !== null && report.metric === metric && report.interval === interval;

  useEffect(() => load_into_state(() => get_activity_report(metric, interval), set_report, set_error_message), [metric, interval]);

  return (
    <CardSection title="Activity in the last 60 days" error_message={error_message}>
      <div className="chart_controls">
        <ChoiceSelect label="Show" value={metric} choices={METRIC_CHOICES} on_change={set_metric} />
        <IntervalSelect interval={interval} on_change={set_interval} />
      </div>
      {!error_message && <ActivityLine points={is_current ? report.items : null} />}
    </CardSection>
  );
}
