import { useEffect, useState } from "react";
import { list_friends } from "../api.js";
import { load_into_state } from "../loading.js";
import FriendRow from "./FriendRow.jsx";
import FriendSection from "./FriendSection.jsx";
import PageButtons from "./PageButtons.jsx";
import PersonList from "./PersonList.jsx";

const FRIEND_PAGE_SIZE = 10;

function show_friends_or_go_back(answer, set_friends, set_page) {
  if (answer.items.length === 0 && answer.page > 1) {
    set_page(answer.page - 1);
    return;
  }
  set_friends(answer);
}

export default function FriendList({ refresh_count, on_changed }) {
  const [page, set_page] = useState(1);
  const [friends, set_friends] = useState(null);
  const [error_message, set_error_message] = useState("");
  const show_friends = (answer) => show_friends_or_go_back(answer, set_friends, set_page);

  useEffect(() => load_into_state(() => list_friends(page, FRIEND_PAGE_SIZE), show_friends, set_error_message), [page, refresh_count]);

  return (
    <FriendSection title="My friends" count={friends ? friends.total : 0} error_message={error_message}>
      <PersonList people={friends && friends.items} empty_text="You have no friends yet. Look at the suggestions.">
        {friends && friends.items.map((friend) => <FriendRow key={friend.user_id} friend={friend} on_changed={on_changed} />)}
      </PersonList>
      {friends && <PageButtons page={friends.page} page_size={friends.page_size} total={friends.total} on_change={set_page} />}
    </FriendSection>
  );
}
