import { POLICY_LABELS, format_date_time } from "../formatting.js";

export default function NoteMeta({ note, on_show_ply }) {
  return (
    <p className="note_meta">
      <strong>{note.author_username}</strong> · {format_date_time(note.created_at)} · <span className="badge">{POLICY_LABELS[note.comment_policy]}</span>
      {note.ply !== null && <button type="button" className="link_button" onClick={() => on_show_ply(note.ply)}>Move {note.ply}</button>}
    </p>
  );
}
