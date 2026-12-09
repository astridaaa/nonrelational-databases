import { useState } from "react";
import NoteFormFields from "./NoteFormFields.jsx";

const IDLE_STATUS = { is_sending: false, error_message: "" };

function build_initial_values(initial_note) {
  if (initial_note) {
    return { text: initial_note.text, policy: initial_note.comment_policy, is_attached: false };
  }
  return { text: "", policy: "", is_attached: false };
}

function reset_form(initial_note, set_values, set_status) {
  set_values(build_initial_values(initial_note));
  set_status(IDLE_STATUS);
}

export default function NoteForm({ is_new_note, submit_label, initial_note, on_submit, on_cancel }) {
  const [values, set_values] = useState(() => build_initial_values(initial_note));
  const [status, set_status] = useState(IDLE_STATUS);

  function handle_submit(event) {
    event.preventDefault();
    set_status({ is_sending: true, error_message: "" });
    on_submit(values)
      .then(() => reset_form(initial_note, set_values, set_status))
      .catch((error) => set_status({ is_sending: false, error_message: error.message }));
  }

  return (
    <form className="note_form" onSubmit={handle_submit}>
      <NoteFormFields is_new_note={is_new_note} values={values} on_change={(name, value) => set_values({ ...values, [name]: value })} />
      <div className="form_buttons">
        <button type="submit" disabled={status.is_sending}>{status.is_sending ? "Saving..." : submit_label}</button>
        {on_cancel && <button type="button" className="secondary_button" onClick={on_cancel}>Cancel</button>}
      </div>
      {status.error_message && <p className="error" role="alert">{status.error_message}</p>}
    </form>
  );
}
