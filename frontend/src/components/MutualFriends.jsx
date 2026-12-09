import { useEffect, useState } from "react";
import { list_mutual_friends } from "../api.js";
import { load_into_state } from "../loading.js";

function describe_mutual_friends(mutual, error_message) {
  if (error_message) {
    return error_message;
  }
  if (mutual === null) {
    return "Loading...";
  }
  if (mutual.count === 0) {
    return "No mutual friends";
  }
  return mutual.items.map((person) => `${person.display_name} (@${person.username})`).join(", ");
}

function load_on_first_open(is_open, mutual, user_id, set_mutual, set_error_message) {
  if (!is_open || mutual !== null) {
    return undefined;
  }
  return load_into_state(() => list_mutual_friends(user_id), set_mutual, set_error_message);
}

export default function MutualFriends({ user_id }) {
  const [is_open, set_is_open] = useState(false);
  const [mutual, set_mutual] = useState(null);
  const [error_message, set_error_message] = useState("");

  useEffect(() => load_on_first_open(is_open, mutual, user_id, set_mutual, set_error_message), [is_open, mutual, user_id]);

  return (
    <>
      <button type="button" className="secondary_button" aria-expanded={is_open} onClick={() => set_is_open(!is_open)}>Mutual friends</button>
      {is_open && <p className={error_message ? "mutual_friends error_text" : "mutual_friends"}>{describe_mutual_friends(mutual, error_message)}</p>}
    </>
  );
}
