import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AXIS_LINE, AXIS_TICK, BAR_MAX_WIDTH, CHART_COLOR, CHART_MARGIN, GRID_COLOR } from "../chart_settings.js";

const ROW_HEIGHT = 30;
const AXIS_HEIGHT = 40;
const LABEL_WIDTH = 220;
const BAR_END_CORNERS = [0, 4, 4, 0];

export default function ReportBars({ rows, value_key, value_label, format_detail, empty_text }) {
  if (rows === null) {
    return <p className="muted">Loading...</p>;
  }
  if (rows.length === 0) {
    return <p className="muted">{empty_text}</p>;
  }
  const format_tooltip = (value, name, entry) => [`${value} (${format_detail(entry.payload)})`, value_label];
  return (
    <ResponsiveContainer width="100%" height={rows.length * ROW_HEIGHT + AXIS_HEIGHT}>
      <BarChart data={rows} layout="vertical" margin={CHART_MARGIN}>
        <CartesianGrid stroke={GRID_COLOR} horizontal={false} />
        <XAxis type="number" tick={AXIS_TICK} axisLine={false} tickLine={false} />
        <YAxis type="category" dataKey="group" tick={AXIS_TICK} axisLine={AXIS_LINE} tickLine={false} width={LABEL_WIDTH} interval={0} />
        <Tooltip formatter={format_tooltip} cursor={{ fill: GRID_COLOR }} />
        <Bar dataKey={value_key} fill={CHART_COLOR} radius={BAR_END_CORNERS} maxBarSize={BAR_MAX_WIDTH} isAnimationActive={false} />
      </BarChart>
    </ResponsiveContainer>
  );
}
