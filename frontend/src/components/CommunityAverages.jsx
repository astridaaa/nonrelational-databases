import { useEffect, useState } from "react";
import { get_community_averages } from "../api.js";
import { load_into_state } from "../loading.js";
import CardSection from "./CardSection.jsx";

function build_facts(report) {
  return [
    ["Comments per note", report.comments_per_note, `${report.comments} comments, ${report.notes} notes`],
    ["Likes per note", report.likes_per_note, `${report.likes} likes, ${report.notes} notes`],
    ["Friends per user", report.friends_per_user, `${report.friendships} friendships, ${report.users} users`],
  ];
}

function AverageFacts({ report }) {
  return (
    <dl className="game_facts">
      {build_facts(report).map((fact) => (
        <div key={fact[0]} className="game_fact">
          <dt>{fact[0]}</dt>
          <dd>{fact[1]}</dd>
          <dd className="muted">{fact[2]}</dd>
        </div>
      ))}
    </dl>
  );
}

export default function CommunityAverages() {
  const [report, set_report] = useState(null);
  const [error_message, set_error_message] = useState("");

  useEffect(() => load_into_state(get_community_averages, set_report, set_error_message), []);

  return (
    <CardSection title="Community averages" error_message={error_message}>
      {!error_message && report === null && <p className="muted">Loading...</p>}
      {report && <AverageFacts report={report} />}
    </CardSection>
  );
}
