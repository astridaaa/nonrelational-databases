import { remove_friend } from "../api.js";
import { format_date } from "../formatting.js";
import ActionButton from "./ActionButton.jsx";
import MutualFriends from "./MutualFriends.jsx";
import PersonRow from "./PersonRow.jsx";

export default function FriendRow({ friend, on_changed }) {
  return (
    <PersonRow person={friend} detail={`Friends since ${format_date(friend.since)}`}>
      <MutualFriends user_id={friend.user_id} />
      <ActionButton
        label="Remove"
        question={`Remove ${friend.display_name} from your friends?`}
        send_action={() => remove_friend(friend.user_id)}
        on_changed={on_changed}
      />
    </PersonRow>
  );
}
