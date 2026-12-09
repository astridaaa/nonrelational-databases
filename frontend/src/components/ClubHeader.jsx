import { send_join_request } from "../api.js";
import { format_count, format_date } from "../formatting.js";
import ActionButton from "./ActionButton.jsx";
import VisibilityBadge from "./VisibilityBadge.jsx";

const CONFLICT_STATUS = 409;

export default function ClubHeader({ club, my_role, on_changed }) {
  const can_ask_to_join = my_role === null && club.visibility === "public";
  return (
    <div className="club_header">
      <h1>{club.name} <VisibilityBadge visibility={club.visibility} /></h1>
      {club.description && <p className="club_full_description">{club.description}</p>}
      <p className="muted">Created {format_date(club.created_at)} · {format_count(club.members.length, "member", "members")}</p>
      {can_ask_to_join && (
        <div className="form_buttons">
          <ActionButton label="Ask to join" done_label="Request sent" send_action={() => send_join_request(club.id)} on_changed={on_changed} refresh_statuses={[CONFLICT_STATUS]} />
        </div>
      )}
    </div>
  );
}
