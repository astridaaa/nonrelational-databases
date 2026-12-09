import { useState } from "react";
import { invite_user_to_club } from "../api.js";
import ActionButton from "./ActionButton.jsx";

function choose_user_id(choices, chosen_id) {
  const is_still_there = choices.some((friend) => friend.user_id === chosen_id);
  return is_still_there ? chosen_id : choices[0].user_id;
}

export default function InviteChoices({ club_id, choices }) {
  const [chosen_id, set_chosen_id] = useState("");
  const user_id = choose_user_id(choices, chosen_id);

  return (
    <div className="inline_field">
      <label className="inline_field">
        Friend
        <select value={user_id} onChange={(event) => set_chosen_id(event.target.value)}>
          {choices.map((friend) => <option key={friend.user_id} value={friend.user_id}>{friend.display_name} (@{friend.username})</option>)}
        </select>
      </label>
      <ActionButton key={user_id} label="Invite" done_label="Invitation sent" send_action={() => invite_user_to_club(club_id, user_id)} on_changed={() => null} />
    </div>
  );
}
