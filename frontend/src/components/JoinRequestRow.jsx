import { approve_join_request, reject_join_request } from "../api.js";
import ActionButton from "./ActionButton.jsx";
import PersonRow from "./PersonRow.jsx";

const REFRESH_STATUSES = [404, 409];

export default function JoinRequestRow({ club_id, person, on_changed }) {
  return (
    <PersonRow person={person}>
      <ActionButton label="Approve" send_action={() => approve_join_request(club_id, person.user_id)} on_changed={on_changed} refresh_statuses={REFRESH_STATUSES} />
      <ActionButton label="Reject" send_action={() => reject_join_request(club_id, person.user_id)} on_changed={on_changed} refresh_statuses={REFRESH_STATUSES} />
    </PersonRow>
  );
}
