import { useState } from "react";
import { PLAYER_PAGE, go_to_page } from "../navigation.js";
import CardSection from "./CardSection.jsx";

function open_player_page(event, username) {
  event.preventDefault();
  if (username.trim()) {
    go_to_page(PLAYER_PAGE, username.trim());
  }
}

export default function PlayerLookup() {
  const [username, set_username] = useState("");

  return (
    <CardSection title="Player reports">
      <p className="muted">Win rate per opening and rating over time are on the player page.</p>
      <form className="player_lookup" onSubmit={(event) => open_player_page(event, username)}>
        <input aria-label="Player name" placeholder="Player name" value={username} onChange={(event) => set_username(event.target.value)} />
        <button type="submit">Open player</button>
      </form>
    </CardSection>
  );
}
