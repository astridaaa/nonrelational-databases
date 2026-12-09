import { send_friend_request } from "../api.js";
import { format_count } from "../formatting.js";
import ActionButton from "./ActionButton.jsx";
import MutualFriends from "./MutualFriends.jsx";
import PersonRow from "./PersonRow.jsx";

export default function SuggestionRow({ person, on_changed }) {
  return (
    <PersonRow person={person} detail={format_count(person.mutual_friends, "mutual friend", "mutual friends")}>
      <MutualFriends user_id={person.user_id} />
      <ActionButton label="Add friend" done_label="Request sent" send_action={() => send_friend_request(person.user_id)} on_changed={on_changed} />
    </PersonRow>
  );
}
