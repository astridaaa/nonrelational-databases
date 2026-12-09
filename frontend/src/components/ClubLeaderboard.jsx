import { useEffect, useState } from "react";
import { get_club_leaderboard } from "../api.js";
import { SPEED_NAMES } from "../formatting.js";
import { load_into_state } from "../loading.js";
import CardSection from "./CardSection.jsx";
import LeaderboardTable from "./LeaderboardTable.jsx";

const DEFAULT_SPEED = "blitz";

export default function ClubLeaderboard({ club_id, refresh_count }) {
  const [speed, set_speed] = useState(DEFAULT_SPEED);
  const [leaderboard, set_leaderboard] = useState(null);
  const [error_message, set_error_message] = useState("");
  const is_current = leaderboard !== null && leaderboard.speed === speed;

  useEffect(() => load_into_state(() => get_club_leaderboard(club_id, speed), set_leaderboard, set_error_message), [club_id, speed, refresh_count]);

  return (
    <CardSection title="Leaderboard" error_message={error_message}>
      <label className="inline_field">
        Speed
        <select value={speed} onChange={(event) => set_speed(event.target.value)}>
          {SPEED_NAMES.map((name) => <option key={name} value={name}>{name}</option>)}
        </select>
      </label>
      {!error_message && <LeaderboardTable entries={is_current ? leaderboard.items : null} />}
    </CardSection>
  );
}
