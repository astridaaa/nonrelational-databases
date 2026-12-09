import { useEffect, useState } from "react";
import { list_friend_requests } from "../api.js";
import { load_into_state } from "../loading.js";
import FriendSection from "./FriendSection.jsx";
import IncomingRequestRow from "./IncomingRequestRow.jsx";
import PersonList from "./PersonList.jsx";
import PersonRow from "./PersonRow.jsx";

export default function FriendRequests({ refresh_count, on_changed }) {
  const [requests, set_requests] = useState(null);
  const [error_message, set_error_message] = useState("");
  const incoming = requests && requests.incoming;
  const outgoing = requests && requests.outgoing;

  useEffect(() => load_into_state(list_friend_requests, set_requests, set_error_message), [refresh_count]);

  return (
    <FriendSection title="Requests to you" count={incoming ? incoming.length : 0} error_message={error_message}>
      <PersonList people={incoming} empty_text="No requests.">
        {incoming && incoming.map((person) => <IncomingRequestRow key={person.user_id} person={person} on_changed={on_changed} />)}
      </PersonList>
      <h3>Requests you sent ({outgoing ? outgoing.length : 0})</h3>
      <PersonList people={outgoing} empty_text="No requests.">
        {outgoing && outgoing.map((person) => <PersonRow key={person.user_id} person={person} detail="Waiting for an answer" />)}
      </PersonList>
    </FriendSection>
  );
}
