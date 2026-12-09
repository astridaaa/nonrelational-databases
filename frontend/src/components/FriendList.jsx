import { useEffect, useState } from "react";
import { list_friends } from "../api.js";
import { load_into_state, show_page_or_go_back } from "../loading.js";
import CardSection from "./CardSection.jsx";
import FriendRow from "./FriendRow.jsx";
import ItemList from "./ItemList.jsx";
import PageButtons from "./PageButtons.jsx";

const FRIEND_PAGE_SIZE = 10;

export default function FriendList({ refresh_count, on_changed }) {
  const [page, set_page] = useState(1);
  const [friends, set_friends] = useState(null);
  const [error_message, set_error_message] = useState("");
  const show_friends = (answer) => show_page_or_go_back(answer, set_friends, set_page);

  useEffect(() => load_into_state(() => list_friends(page, FRIEND_PAGE_SIZE), show_friends, set_error_message), [page, refresh_count]);

  return (
    <CardSection title="My friends" count={friends ? friends.total : 0} error_message={error_message}>
      <ItemList items={friends && friends.items} empty_text="You have no friends yet. Look at the suggestions.">
        {friends && friends.items.map((friend) => <FriendRow key={friend.user_id} friend={friend} on_changed={on_changed} />)}
      </ItemList>
      {friends && <PageButtons page={friends.page} page_size={friends.page_size} total={friends.total} on_change={set_page} />}
    </CardSection>
  );
}
