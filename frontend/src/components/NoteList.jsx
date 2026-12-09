import { useEffect, useState } from "react";
import { create_note, list_game_notes } from "../api.js";
import { load_while_shown } from "../loading.js";
import NoteForm from "./NoteForm.jsx";
import NoteItem from "./NoteItem.jsx";
import PageButtons from "./PageButtons.jsx";

const NOTE_PAGE_SIZE = 10;

function build_note_request(values, current_ply) {
  const note = { text: values.text };
  if (values.is_attached) {
    note.ply = current_ply;
  }
  if (values.policy) {
    note.comment_policy = values.policy;
  }
  return note;
}

function add_note_to_page(notes, note) {
  return { ...notes, total: notes.total + 1, items: [note, ...notes.items] };
}

function remove_note_from_page(notes, note_id) {
  return { ...notes, total: notes.total - 1, items: notes.items.filter((note) => note.id !== note_id) };
}

export default function NoteList({ game_id, current_user, current_ply, on_show_ply }) {
  const [page, set_page] = useState(1);
  const [notes, set_notes] = useState(null);
  const [error_message, set_error_message] = useState("");

  useEffect(() => load_while_shown(() => list_game_notes(game_id, page, NOTE_PAGE_SIZE), set_notes, (error) => set_error_message(error.message)), [game_id, page]);

  function save_note(values) {
    return create_note(game_id, build_note_request(values, current_ply)).then((note) => set_notes((old) => add_note_to_page(old, note)));
  }

  return (
    <section className="notes" aria-label="Notes">
      <h2>Notes</h2>
      {current_user ? <NoteForm is_new_note submit_label="Save note" on_submit={save_note} /> : <p><a href="#/login">Log in to write notes</a></p>}
      {error_message && <p className="error">{error_message}</p>}
      {notes === null && !error_message && <p className="muted">Loading...</p>}
      {notes !== null && notes.items.length === 0 && <p className="muted">No notes yet.</p>}
      {notes !== null && notes.items.map((note) => (
        <NoteItem key={note.id} initial_note={note} current_user={current_user} on_show_ply={on_show_ply} on_deleted={(note_id) => set_notes((old) => remove_note_from_page(old, note_id))} />
      ))}
      {notes !== null && <PageButtons page={notes.page} page_size={notes.page_size} total={notes.total} on_change={set_page} />}
    </section>
  );
}
