import { useEffect, useState } from "react";
import { load_into_state, show_page_or_go_back } from "../loading.js";
import CardSection from "./CardSection.jsx";
import ClubRow from "./ClubRow.jsx";
import ItemList from "./ItemList.jsx";
import PageButtons from "./PageButtons.jsx";

const CLUB_PAGE_SIZE = 10;

export default function ClubList({ tab, refresh_count, on_changed }) {
  const [page, set_page] = useState(1);
  const [clubs, set_clubs] = useState(null);
  const [error_message, set_error_message] = useState("");
  const show_clubs = (answer) => show_page_or_go_back(answer, set_clubs, set_page);

  useEffect(() => load_into_state(() => tab.load_clubs(page, CLUB_PAGE_SIZE), show_clubs, set_error_message), [tab, page, refresh_count]);

  return (
    <CardSection title={tab.label} count={clubs ? clubs.total : 0} error_message={error_message}>
      <ItemList items={clubs && clubs.items} empty_text={tab.empty_text}>
        {clubs && clubs.items.map((club) => <ClubRow key={club.id} club={club} is_invitation={tab.is_invitation} on_changed={on_changed} />)}
      </ItemList>
      {clubs && <PageButtons page={clubs.page} page_size={clubs.page_size} total={clubs.total} on_change={set_page} />}
    </CardSection>
  );
}
