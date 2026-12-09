import { delete_club } from "../api.js";
import { CLUBS_PAGE, go_to_page } from "../navigation.js";
import ActionButton from "./ActionButton.jsx";

export default function DeleteClubButton({ club }) {
  return (
    <div className="owner_tools">
      <p className="muted">The owner cannot leave, delete the club instead.</p>
      <ActionButton
        label="Delete club"
        question={`Delete ${club.name}? This cannot be undone.`}
        send_action={() => delete_club(club.id)}
        on_changed={() => go_to_page(CLUBS_PAGE)}
      />
    </div>
  );
}
