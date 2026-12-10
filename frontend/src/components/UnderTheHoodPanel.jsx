import { useEffect, useState } from "react";
import { get_recent_calls, listen_to_recent_calls } from "../api.js";
import RecentCall from "./RecentCall.jsx";

const SHOWN_CALL_LIMIT = 60;

function follow_recent_calls(set_calls) {
  set_calls(get_recent_calls());
  return listen_to_recent_calls((call) => set_calls((previous) => [call, ...previous].slice(0, SHOWN_CALL_LIMIT)));
}

export default function UnderTheHoodPanel() {
  const [is_open, set_is_open] = useState(false);
  const [calls, set_calls] = useState([]);

  useEffect(() => follow_recent_calls(set_calls), []);

  return (
    <aside>
      {is_open && (
        <section className="hood_panel" aria-label="Under the hood">
          <h2>Recent API calls</h2>
          {calls.length === 0 && <p className="muted">No calls yet.</p>}
          <ol className="hood_list">
            {calls.map((call) => <RecentCall key={call.id} call={call} />)}
          </ol>
        </section>
      )}
      <button type="button" className="hood_toggle" aria-expanded={is_open} onClick={() => set_is_open(!is_open)}>
        {is_open ? "Close" : "Under the hood"}
      </button>
    </aside>
  );
}
