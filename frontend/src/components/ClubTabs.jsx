import { CLUB_TABS } from "../club_tabs.js";

export default function ClubTabs({ active_tab, on_change }) {
  return (
    <div className="tab_buttons" role="group" aria-label="Club lists">
      {CLUB_TABS.map((tab) => (
        <button
          key={tab.name}
          type="button"
          className="tab_button"
          aria-pressed={tab.name === active_tab.name}
          onClick={() => on_change(tab)}
        >
          {tab.label}
        </button>
      ))}
    </div>
  );
}
