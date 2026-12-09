import { useState } from "react";
import { create_comment } from "../api.js";

const IDLE_STATUS = { is_sending: false, error_message: "" };

export default function CommentForm({ note_id, on_created }) {
  const [text, set_text] = useState("");
  const [status, set_status] = useState(IDLE_STATUS);

  function handle_submit(event) {
    event.preventDefault();
    set_status({ is_sending: true, error_message: "" });
    create_comment(note_id, text)
      .then((comment) => {
        set_text("");
        set_status(IDLE_STATUS);
        on_created(comment);
      })
      .catch((error) => set_status({ is_sending: false, error_message: error.message }));
  }

  return (
    <form className="comment_form" onSubmit={handle_submit}>
      <input aria-label="Comment text" value={text} onChange={(event) => set_text(event.target.value)} placeholder="Write a comment" required />
      <button type="submit" disabled={status.is_sending}>Comment</button>
      {status.error_message && <p className="error" role="alert">{status.error_message}</p>}
    </form>
  );
}
