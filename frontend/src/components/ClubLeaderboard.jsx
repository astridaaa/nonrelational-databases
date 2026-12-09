import { useEffect, useState } from "react";
import { get_club_leaderboard } from "../api.js";
import { load_into_state } from "../loading.js";
import CardSection from "./CardSection.jsx";
import LeaderboardTable from "./LeaderboardTable.jsx";
import SpeedSelect from "./SpeedSelect.jsx";

const DEFAULT_SPEED = "blitz";

export default function ClubLeaderboard({ club_id, refresh_count }) {
  const [speed, set_speed] = useState(DEFAULT_SPEED);
  const [leaderboard, set_leaderboard] = useState(null);
  const [error_message, set_error_message] = useState("");
  const is_current = leaderboard !== null && leaderboard.speed === speed;

  useEffect(() => load_into_state(() => get_club_leaderboard(club_id, speed), set_leaderboard, set_error_message), [club_id, speed, refresh_count]);

  return (
    <CardSection title="Leaderboard" error_message={error_message}>
      <SpeedSelect speed={speed} on_change={set_speed} />
      {!error_message && (
        <LeaderboardTable entries={is_current ? leaderboard.items : null} empty_text="No members with a rating for this speed." has_username />
      )}
    </CardSection>
  );
}
