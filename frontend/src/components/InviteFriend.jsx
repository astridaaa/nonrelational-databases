import { useEffect, useState } from "react";
import { list_friends } from "../api.js";
import { load_into_state } from "../loading.js";
import CardSection from "./CardSection.jsx";
import InviteChoices from "./InviteChoices.jsx";

const FRIEND_LIMIT = 100;

function leave_out_members(friends, members) {
  const member_ids = members.map((member) => member.user_id);
  return friends.filter((friend) => !member_ids.includes(friend.user_id));
}

function describe_no_choice(friends) {
  if (friends === null) {
    return "Loading...";
  }
  return friends.total === 0 ? "Add friends first to invite them." : "All your friends are already members.";
}

export default function InviteFriend({ club, refresh_count }) {
  const [friends, set_friends] = useState(null);
  const [error_message, set_error_message] = useState("");
  const choices = friends ? leave_out_members(friends.items, club.members) : [];

  useEffect(() => load_into_state(() => list_friends(1, FRIEND_LIMIT), set_friends, set_error_message), [refresh_count]);

  return (
    <CardSection title="Invite a friend" error_message={error_message}>
      {choices.length === 0 ? <p className="muted">{describe_no_choice(friends)}</p> : <InviteChoices club_id={club.id} choices={choices} />}
    </CardSection>
  );
}
