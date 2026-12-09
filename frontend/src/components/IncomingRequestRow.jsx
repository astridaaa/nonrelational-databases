import { accept_friend_request, decline_friend_request } from "../api.js";
import ActionButton from "./ActionButton.jsx";
import PersonRow from "./PersonRow.jsx";

const NOT_FOUND_STATUS = 404;

export default function IncomingRequestRow({ person, on_changed }) {
  return (
    <PersonRow person={person}>
      <ActionButton label="Accept" send_action={() => accept_friend_request(person.user_id)} on_changed={on_changed} refresh_statuses={[NOT_FOUND_STATUS]} />
      <ActionButton label="Decline" send_action={() => decline_friend_request(person.user_id)} on_changed={on_changed} refresh_statuses={[NOT_FOUND_STATUS]} />
    </PersonRow>
  );
}
