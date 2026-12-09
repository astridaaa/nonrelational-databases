import { useState } from "react";

const IDLE_STATE = { is_running: false, is_done: false, error_message: "" };

function report_failure(error, refresh_status, set_state, on_changed) {
  set_state({ ...IDLE_STATE, error_message: error.message });
  if (error.status === refresh_status) {
    on_changed();
  }
}

function report_success(set_state, on_changed) {
  set_state({ ...IDLE_STATE, is_done: true });
  on_changed();
}

export default function ActionButton({ label, done_label, question, send_action, on_changed, refresh_status }) {
  const [state, set_state] = useState(IDLE_STATE);

  function handle_click() {
    if (question && !window.confirm(question)) {
      return;
    }
    set_state({ ...IDLE_STATE, is_running: true });
    send_action()
      .then(() => report_success(set_state, on_changed))
      .catch((error) => report_failure(error, refresh_status, set_state, on_changed));
  }

  if (state.is_done && done_label) {
    return <span className="done_text">{done_label}</span>;
  }
  return (
    <>
      <button type="button" className="secondary_button" disabled={state.is_running} onClick={handle_click}>{label}</button>
      {state.error_message && <span className="error_text" role="alert">{state.error_message}</span>}
    </>
  );
}
