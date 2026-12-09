import CardSection from "./CardSection.jsx";
import DeleteClubButton from "./DeleteClubButton.jsx";
import MemberRow from "./MemberRow.jsx";

export default function ClubMembers({ club, my_role, my_id, on_changed }) {
  return (
    <CardSection title="Members" count={club.members.length}>
      <ul className="item_list">
        {club.members.map((member) => (
          <MemberRow key={member.user_id} club={club} member={member} my_role={my_role} my_id={my_id} on_changed={on_changed} />
        ))}
      </ul>
      {my_role === "owner" && <DeleteClubButton club={club} />}
    </CardSection>
  );
}
