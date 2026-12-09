import { useState } from "react";
import { delete_note, update_note } from "../api.js";
import CommentList from "./CommentList.jsx";
import LikeButton from "./LikeButton.jsx";
import NoteForm from "./NoteForm.jsx";
import NoteMeta from "./NoteMeta.jsx";

function delete_note_after_question(note_id, on_deleted, set_error_message) {
  if (!window.confirm("Delete this note?")) {
    return;
  }
  delete_note(note_id)
    .then(() => on_deleted(note_id))
    .catch((error) => set_error_message(error.message));
}

function save_note_changes(note_id, values, set_note, set_is_editing) {
  return update_note(note_id, { text: values.text, comment_policy: values.policy }).then((changed_note) => {
    set_note(changed_note);
    set_is_editing(false);
  });
}

export default function NoteItem({ initial_note, current_user, on_show_ply, on_deleted }) {
  const [note, set_note] = useState(initial_note);
  const [is_editing, set_is_editing] = useState(false);
  const [is_comments_open, set_is_comments_open] = useState(false);
  const [error_message, set_error_message] = useState("");
  const is_author = current_user !== null && current_user.id === note.author_id;

  return (
    <article className="note">
      <NoteMeta note={note} on_show_ply={on_show_ply} />
      {is_editing ? <NoteForm submit_label="Save changes" initial_note={note} on_submit={(values) => save_note_changes(note.id, values, set_note, set_is_editing)} on_cancel={() => set_is_editing(false)} /> : <p className="note_text">{note.text}</p>}
      <div className="note_actions">
        <LikeButton note_id={note.id} like_count={note.like_count} current_user={current_user} on_count_change={(like_count) => set_note((old) => ({ ...old, like_count: like_count }))} />
        <button type="button" className="secondary_button" aria-expanded={is_comments_open} onClick={() => set_is_comments_open(!is_comments_open)}>Comments ({note.comment_count})</button>
        {is_author && !is_editing && <button type="button" className="secondary_button" onClick={() => set_is_editing(true)}>Edit</button>}
        {is_author && <button type="button" className="secondary_button" onClick={() => delete_note_after_question(note.id, on_deleted, set_error_message)}>Delete</button>}
      </div>
      {error_message && <p className="error" role="alert">{error_message}</p>}
      {is_comments_open && <CommentList note_id={note.id} current_user={current_user} on_comment_added={() => set_note((old) => ({ ...old, comment_count: old.comment_count + 1 }))} />}
    </article>
  );
}
