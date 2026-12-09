import { change_member_role, remove_club_member } from "../api.js";
import { CLUBS_PAGE, go_to_page } from "../navigation.js";
import ActionButton from "./ActionButton.jsx";

function build_role_button(club, member, on_changed) {
  const new_role = member.role === "moderator" ? "member" : "moderator";
  const label = new_role === "moderator" ? "Make moderator" : "Make member";
  return <ActionButton label={label} send_action={() => change_member_role(club.id, member.user_id, new_role)} on_changed={on_changed} />;
}

function build_remove_button(club, member, on_changed) {
  const question = `Remove ${member.username} from ${club.name}?`;
  return <ActionButton label="Remove" question={question} send_action={() => remove_club_member(club.id, member.user_id)} on_changed={on_changed} />;
}

function build_leave_button(club, member) {
  const leave_club = () => remove_club_member(club.id, member.user_id);
  return <ActionButton label="Leave club" question={`Leave ${club.name}?`} send_action={leave_club} on_changed={() => go_to_page(CLUBS_PAGE)} />;
}

export default function MemberButtons({ club, member, my_role, is_me, on_changed }) {
  if (is_me) {
    return member.role === "owner" ? null : build_leave_button(club, member);
  }
  if (my_role === "owner") {
    return <>{build_role_button(club, member, on_changed)}{build_remove_button(club, member, on_changed)}</>;
  }
  if (my_role === "moderator" && member.role === "member") {
    return build_remove_button(club, member, on_changed);
  }
  return null;
}
