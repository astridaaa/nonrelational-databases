import { useEffect, useState } from "react";
import { list_friend_suggestions } from "../api.js";
import { load_into_state } from "../loading.js";
import FriendSection from "./FriendSection.jsx";
import PersonList from "./PersonList.jsx";
import SuggestionRow from "./SuggestionRow.jsx";

export default function FriendSuggestions({ refresh_count, on_changed }) {
  const [suggestions, set_suggestions] = useState(null);
  const [error_message, set_error_message] = useState("");
  const items = suggestions && suggestions.items;

  useEffect(() => load_into_state(list_friend_suggestions, set_suggestions, set_error_message), [refresh_count]);

  return (
    <FriendSection title="People you may know" count={items ? items.length : 0} error_message={error_message}>
      <PersonList people={items} empty_text="No suggestions yet. Suggestions appear when your friends have friends.">
        {items && items.map((person) => <SuggestionRow key={person.user_id} person={person} on_changed={on_changed} />)}
      </PersonList>
    </FriendSection>
  );
}
