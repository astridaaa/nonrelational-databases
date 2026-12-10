import { useState } from "react";
import { create_game_database } from "../api.js";

const NAME_LENGTH_LIMIT = 60;
const IDLE_STATUS = { is_sending: false, error_message: "" };

function send_new_database(name, set_status, on_sent) {
  set_status({ is_sending: true, error_message: "" });
  create_game_database(name)
    .then(() => {
      set_status(IDLE_STATUS);
      on_sent();
    })
    .catch((error) => set_status({ is_sending: false, error_message: error.message }));
}

export default function CreateDatabaseForm({ on_created }) {
  const [name, set_name] = useState("");
  const [status, set_status] = useState(IDLE_STATUS);

  function handle_submit(event) {
    event.preventDefault();
    send_new_database(name, set_status, () => {
      set_name("");
      on_created();
    });
  }

  return (
    <form className="card_section database_form" aria-label="Create a game database" onSubmit={handle_submit}>
      <label className="field">
        <span>New database name</span>
        <input value={name} onChange={(event) => set_name(event.target.value)} maxLength={NAME_LENGTH_LIMIT} required />
      </label>
      <button type="submit" disabled={status.is_sending}>{status.is_sending ? "Please wait..." : "Create database"}</button>
      {status.error_message && <p className="error" role="alert">{status.error_message}</p>}
    </form>
  );
}
