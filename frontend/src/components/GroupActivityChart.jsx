import { useEffect, useState } from "react";
import { get_activity_by_group } from "../api.js";
import { format_count } from "../formatting.js";
import { load_into_state } from "../loading.js";
import CardSection from "./CardSection.jsx";
import ChoiceSelect from "./ChoiceSelect.jsx";
import ReportBars from "./ReportBars.jsx";

const GROUP_CHOICES = [
  { value: "age", label: "Age group" },
  { value: "writer", label: "Writers and others" },
];

const GROUP_LABELS = {
  under_18: "Under 18",
  "18_24": "18 to 24",
  "25_34": "25 to 34",
  "35_plus": "35 and older",
  writers: "Wrote a note or comment",
  others: "Others",
};

function format_group_detail(row) {
  return `${format_count(row.actions, "action", "actions")}, ${format_count(row.users, "user", "users")}`;
}

function build_rows(items) {
  return items.map((item) => ({ ...item, group: `${GROUP_LABELS[item.group]} (${item.users})` }));
}

export default function GroupActivityChart() {
  const [group_by, set_group_by] = useState("age");
  const [report, set_report] = useState(null);
  const [error_message, set_error_message] = useState("");
  const is_current = report !== null && report.group_by === group_by;

  useEffect(() => load_into_state(() => get_activity_by_group(group_by), set_report, set_error_message), [group_by]);

  return (
    <CardSection title="Actions per active user per day" error_message={error_message}>
      <div className="chart_controls">
        <ChoiceSelect label="Compare" value={group_by} choices={GROUP_CHOICES} on_change={set_group_by} />
      </div>
      <p className="muted">Last 60 days. The number of users is in brackets.</p>
      {!error_message && (
        <ReportBars rows={is_current ? build_rows(report.items) : null} value_key="actions_per_active_user_per_day" value_label="Actions per day" format_detail={format_group_detail} empty_text="No actions yet." />
      )}
    </CardSection>
  );
}
