import { send_friend_request } from "../api.js";
import ActionButton from "./ActionButton.jsx";
import MutualFriends from "./MutualFriends.jsx";
import PersonRow from "./PersonRow.jsx";

function describe_mutual_count(count) {
  return count === 1 ? "1 mutual friend" : `${count} mutual friends`;
}

export default function SuggestionRow({ person, on_changed }) {
  return (
    <PersonRow person={person} detail={describe_mutual_count(person.mutual_friends)}>
      <MutualFriends user_id={person.user_id} />
      <ActionButton label="Add friend" done_label="Request sent" send_action={() => send_friend_request(person.user_id)} on_changed={on_changed} />
    </PersonRow>
  );
}
