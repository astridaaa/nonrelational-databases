import ClubHeader from "./ClubHeader.jsx";
import ClubLeaderboard from "./ClubLeaderboard.jsx";
import ClubMembers from "./ClubMembers.jsx";
import InviteFriend from "./InviteFriend.jsx";
import JoinRequests from "./JoinRequests.jsx";

const MANAGER_ROLES = ["owner", "moderator"];

function find_my_role(club, my_id) {
  const my_member = club.members.find((member) => member.user_id === my_id);
  return my_member ? my_member.role : null;
}

export default function ClubDetails({ club, my_id, refresh_count, on_changed }) {
  const my_role = find_my_role(club, my_id);
  const can_manage = MANAGER_ROLES.includes(my_role);
  return (
    <main className="page">
      <ClubHeader club={club} my_role={my_role} on_changed={on_changed} />
      <div className="card_sections">
        <ClubMembers club={club} my_role={my_role} my_id={my_id} on_changed={on_changed} />
        {can_manage && <JoinRequests club_id={club.id} refresh_count={refresh_count} on_changed={on_changed} />}
        {can_manage && <InviteFriend club={club} refresh_count={refresh_count} />}
        <ClubLeaderboard club_id={club.id} refresh_count={refresh_count} />
      </div>
    </main>
  );
}
