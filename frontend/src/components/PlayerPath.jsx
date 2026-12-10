import { useEffect, useState } from "react";
import { get_player_path } from "../api.js";
import { load_while_shown } from "../loading.js";
import CardSection from "./CardSection.jsx";
import PlayerPathChain from "./PlayerPathChain.jsx";

const NO_RESULT = { answer: null, error_message: "" };

function load_path(username, request, set_result) {
  if (request === null) {
    return undefined;
  }
  set_result(NO_RESULT);
  return load_while_shown(
    () => get_player_path(username, request.end_player),
    (answer) => set_result({ answer: answer, error_message: "" }),
    (error) => set_result({ answer: null, error_message: error.message }),
  );
}

function ask_for_path(event, end_player, set_request) {
  event.preventDefault();
  if (end_player.trim()) {
    set_request({ end_player: end_player.trim() });
  }
}

export default function PlayerPath({ username }) {
  const [end_player, set_end_player] = useState("");
  const [request, set_request] = useState(null);
  const [result, set_result] = useState(NO_RESULT);

  useEffect(() => load_path(username, request, set_result), [username, request]);

  return (
    <CardSection title="Path to another player" error_message={result.error_message}>
      <p className="muted">Who played whom, from {username} to another player, in at most 6 steps.</p>
      <form className="player_lookup" onSubmit={(event) => ask_for_path(event, end_player, set_request)}>
        <input aria-label="Other player name" placeholder="Player name" value={end_player} onChange={(event) => set_end_player(event.target.value)} />
        <button type="submit">Find path</button>
      </form>
      {result.answer && <PlayerPathChain path={result.answer} />}
    </CardSection>
  );
}
