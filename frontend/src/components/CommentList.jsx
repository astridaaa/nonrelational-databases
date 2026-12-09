import { useEffect, useState } from "react";
import { list_comments } from "../api.js";
import { format_date_time } from "../formatting.js";
import { load_while_shown } from "../loading.js";
import CommentForm from "./CommentForm.jsx";
import PageButtons from "./PageButtons.jsx";

const COMMENT_PAGE_SIZE = 10;

function add_comment_to_page(comments, comment) {
  return { ...comments, total: comments.total + 1, items: [...comments.items, comment] };
}

export default function CommentList({ note_id, current_user, on_comment_added }) {
  const [page, set_page] = useState(1);
  const [comments, set_comments] = useState(null);
  const [error_message, set_error_message] = useState("");

  useEffect(() => load_while_shown(() => list_comments(note_id, page, COMMENT_PAGE_SIZE), set_comments, (error) => set_error_message(error.message)), [note_id, page]);

  function show_new_comment(comment) {
    set_comments((old) => add_comment_to_page(old, comment));
    on_comment_added();
  }

  return (
    <div className="comments">
      {error_message && <p className="error">{error_message}</p>}
      {comments === null && !error_message && <p className="muted">Loading...</p>}
      {comments !== null && comments.items.length === 0 && <p className="muted">No comments yet.</p>}
      {comments !== null && comments.items.map((comment) => (
        <p key={comment.id} className="comment">
          <strong>{comment.author_username}</strong> <span className="muted">{format_date_time(comment.created_at)}</span><br />
          {comment.text}
        </p>
      ))}
      {comments !== null && comments.total > COMMENT_PAGE_SIZE && <PageButtons page={comments.page} page_size={comments.page_size} total={comments.total} on_change={set_page} />}
      {current_user ? <CommentForm note_id={note_id} on_created={show_new_comment} /> : <p><a href="#/login">Log in to comment</a></p>}
    </div>
  );
}
