import { accept_club_invitation } from "../api.js";
import { format_count } from "../formatting.js";
import ActionButton from "./ActionButton.jsx";
import ClubName from "./ClubName.jsx";
import VisibilityBadge from "./VisibilityBadge.jsx";

const NOT_FOUND_STATUS = 404;

export default function ClubRow({ club, is_invitation, on_changed }) {
  return (
    <li className="club_row">
      <div className="club_summary">
        <div className="club_title">
          <ClubName club={club} is_link={!is_invitation} />
          <VisibilityBadge visibility={club.visibility} />
          <span className="muted">{format_count(club.member_count, "member", "members")}</span>
        </div>
        {club.description && <p className="club_description">{club.description}</p>}
      </div>
      {is_invitation && (
        <ActionButton label="Accept invitation" send_action={() => accept_club_invitation(club.id)} on_changed={on_changed} refresh_statuses={[NOT_FOUND_STATUS]} />
      )}
    </li>
  );
}
