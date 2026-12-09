import { useEffect, useState } from "react";
import { list_join_requests } from "../api.js";
import { load_into_state } from "../loading.js";
import CardSection from "./CardSection.jsx";
import ItemList from "./ItemList.jsx";
import JoinRequestRow from "./JoinRequestRow.jsx";

export default function JoinRequests({ club_id, refresh_count, on_changed }) {
  const [requests, set_requests] = useState(null);
  const [error_message, set_error_message] = useState("");
  const items = requests && requests.items;

  useEffect(() => load_into_state(() => list_join_requests(club_id), set_requests, set_error_message), [club_id, refresh_count]);

  return (
    <CardSection title="Join requests" count={items ? items.length : 0} error_message={error_message}>
      <ItemList items={items} empty_text="No join requests.">
        {items && items.map((person) => <JoinRequestRow key={person.user_id} club_id={club_id} person={person} on_changed={on_changed} />)}
      </ItemList>
    </CardSection>
  );
}
