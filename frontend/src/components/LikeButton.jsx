import { useState } from "react";
import { like_note, unlike_note } from "../api.js";

const ALREADY_DONE_STATUS = 409;
const NOT_FOUND_STATUS = 404;

function change_like(note_id, is_liked, set_is_liked, on_count_change, set_error_message) {
  set_error_message("");
  const request = is_liked ? unlike_note(note_id) : like_note(note_id);
  const expected_error_status = is_liked ? NOT_FOUND_STATUS : ALREADY_DONE_STATUS;
  request
    .then((answer) => {
      set_is_liked(answer.is_liked);
      on_count_change(answer.like_count);
    })
    .catch((error) => {
      if (error.status === expected_error_status) {
        set_is_liked(!is_liked);
        return;
      }
      set_error_message(error.message);
    });
}

export default function LikeButton({ note_id, like_count, current_user, on_count_change }) {
  const [is_liked, set_is_liked] = useState(false);
  const [error_message, set_error_message] = useState("");
  if (!current_user) {
    return <a className="like_link" href="#/login">Log in to like ({like_count})</a>;
  }
  return (
    <>
      <button type="button" className="secondary_button" aria-pressed={is_liked} onClick={() => change_like(note_id, is_liked, set_is_liked, on_count_change, set_error_message)}>
        {is_liked ? "Unlike" : "Like"} ({like_count})
      </button>
      {error_message && <span className="error_text">{error_message}</span>}
    </>
  );
}
