import { ROLE_LABELS, format_date } from "../formatting.js";
import MemberButtons from "./MemberButtons.jsx";
import PersonRow from "./PersonRow.jsx";

function build_member_detail(member) {
  return (
    <>
      <span className={`badge role_${member.role}`}>{ROLE_LABELS[member.role]}</span> Member since {format_date(member.since)}
    </>
  );
}

export default function MemberRow({ club, member, my_role, my_id, on_changed }) {
  return (
    <PersonRow person={member} detail={build_member_detail(member)}>
      <MemberButtons club={club} member={member} my_role={my_role} is_me={member.user_id === my_id} on_changed={on_changed} />
    </PersonRow>
  );
}
