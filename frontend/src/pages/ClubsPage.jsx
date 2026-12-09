import { useState } from "react";
import { PUBLIC_CLUBS_TAB } from "../club_tabs.js";
import ClubList from "../components/ClubList.jsx";
import ClubTabs from "../components/ClubTabs.jsx";
import CreateClubForm from "../components/CreateClubForm.jsx";

export default function ClubsPage() {
  const [active_tab, set_active_tab] = useState(PUBLIC_CLUBS_TAB);
  const [refresh_count, set_refresh_count] = useState(0);
  const on_changed = () => set_refresh_count((count) => count + 1);

  return (
    <main className="page">
      <h1>Clubs</h1>
      <div className="clubs_layout">
        <div className="card_sections">
          <ClubTabs active_tab={active_tab} on_change={set_active_tab} />
          <ClubList key={active_tab.name} tab={active_tab} refresh_count={refresh_count} on_changed={on_changed} />
        </div>
        <CreateClubForm />
      </div>
    </main>
  );
}
