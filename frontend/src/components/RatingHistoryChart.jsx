import { useEffect, useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { get_rating_history } from "../api.js";
import { ACTIVE_LINE_DOT, AXIS_LINE, AXIS_TICK, CHART_COLOR, CHART_HEIGHT, CHART_MARGIN, GRID_COLOR, LINE_DOT } from "../chart_settings.js";
import { format_count } from "../formatting.js";
import { load_into_state } from "../loading.js";
import CardSection from "./CardSection.jsx";
import IntervalSelect from "./IntervalSelect.jsx";
import SpeedSelect from "./SpeedSelect.jsx";

const DEFAULT_INTERVAL = "day";

function format_rating_tooltip(value, name, entry) {
  return [`${value} (${format_count(entry.payload.games, "game", "games")})`, "Average rating"];
}

function RatingLines({ points }) {
  if (points === null) {
    return <p className="muted">Loading...</p>;
  }
  if (points.length === 0) {
    return <p className="muted">No games for this speed.</p>;
  }
  return (
    <ResponsiveContainer width="100%" height={CHART_HEIGHT}>
      <LineChart data={points} margin={CHART_MARGIN}>
        <CartesianGrid stroke={GRID_COLOR} vertical={false} />
        <XAxis dataKey="period_start" tick={AXIS_TICK} axisLine={AXIS_LINE} tickLine={false} />
        <YAxis domain={["auto", "auto"]} tick={AXIS_TICK} axisLine={false} tickLine={false} width={48} />
        <Tooltip formatter={format_rating_tooltip} />
        <Line type="linear" dataKey="average_rating" stroke={CHART_COLOR} strokeWidth={2} dot={LINE_DOT} activeDot={ACTIVE_LINE_DOT} isAnimationActive={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}

export default function RatingHistoryChart({ username, first_speed }) {
  const [speed, set_speed] = useState(first_speed);
  const [interval, set_interval] = useState(DEFAULT_INTERVAL);
  const [history, set_history] = useState(null);
  const [error_message, set_error_message] = useState("");
  const is_current = history !== null && history.speed === speed && history.interval === interval;

  useEffect(() => load_into_state(() => get_rating_history(username, speed, interval), set_history, set_error_message), [username, speed, interval]);

  return (
    <CardSection title="Average rating over time" error_message={error_message}>
      <div className="chart_controls">
        <SpeedSelect speed={speed} on_change={set_speed} />
        <IntervalSelect interval={interval} on_change={set_interval} />
      </div>
      {!error_message && <RatingLines points={is_current ? history.items : null} />}
    </CardSection>
  );
}
