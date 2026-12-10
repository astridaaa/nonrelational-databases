import { useState } from "react";
import { upload_pgn_file } from "../api.js";

const IDLE_STATUS = { is_sending: false, error_message: "" };

function send_pgn_file(database_id, file, set_status, on_sent) {
  set_status({ is_sending: true, error_message: "" });
  upload_pgn_file(database_id, file)
    .then(() => {
      set_status(IDLE_STATUS);
      on_sent();
    })
    .catch((error) => set_status({ is_sending: false, error_message: error.message }));
}

export default function PgnUploadForm({ database_id, is_importing, on_uploaded }) {
  const [file, set_file] = useState(null);
  const [status, set_status] = useState(IDLE_STATUS);
  const is_busy = status.is_sending || is_importing;

  function handle_submit(event) {
    event.preventDefault();
    const form = event.target;
    send_pgn_file(database_id, file, set_status, () => {
      form.reset();
      set_file(null);
      on_uploaded();
    });
  }

  return (
    <form className="upload_form" aria-label="Upload a PGN file" onSubmit={handle_submit}>
      <input type="file" accept=".pgn" aria-label="PGN file" onChange={(event) => set_file(event.target.files[0] || null)} required />
      <button type="submit" className="secondary_button" disabled={is_busy || file === null}>{is_busy ? "Please wait..." : "Upload PGN"}</button>
      {status.error_message && <p className="error" role="alert">{status.error_message}</p>}
    </form>
  );
}
