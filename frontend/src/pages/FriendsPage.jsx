import { useState } from "react";
import FriendList from "../components/FriendList.jsx";
import FriendRequests from "../components/FriendRequests.jsx";
import FriendSuggestions from "../components/FriendSuggestions.jsx";

export default function FriendsPage() {
  const [refresh_count, set_refresh_count] = useState(0);
  const on_changed = () => set_refresh_count((count) => count + 1);

  return (
    <main className="page">
      <h1>Friends</h1>
      <div className="friend_sections">
        <FriendRequests refresh_count={refresh_count} on_changed={on_changed} />
        <FriendList refresh_count={refresh_count} on_changed={on_changed} />
        <FriendSuggestions refresh_count={refresh_count} on_changed={on_changed} />
      </div>
    </main>
  );
}
