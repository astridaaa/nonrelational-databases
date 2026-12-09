import { useState } from "react";
import { create_comment } from "../api.js";

export default function CommentForm({ note_id, on_created }) {
  const [text, set_text] = useState("");
  const [error_message, set_error_message] = useState("");
  const [is_sending, set_is_sending] = useState(false);

  function handle_submit(event) {
    event.preventDefault();
    set_is_sending(true);
    set_error_message("");
    create_comment(note_id, text)
      .then((comment) => {
        set_text("");
        on_created(comment);
      })
      .catch((error) => set_error_message(error.message))
      .finally(() => set_is_sending(false));
  }

  return (
    <form className="comment_form" onSubmit={handle_submit}>
      <input aria-label="Comment text" value={text} onChange={(event) => set_text(event.target.value)} placeholder="Write a comment" required />
      <button type="submit" disabled={is_sending}>Comment</button>
      {error_message && <p className="error" role="alert">{error_message}</p>}
    </form>
  );
}
