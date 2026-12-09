import { format_date_time } from "../formatting.js";

export default function CommentItem({ comment }) {
  return (
    <p className="comment">
      <strong>{comment.author_username}</strong> <span className="muted">{format_date_time(comment.created_at)}</span><br />
      {comment.text}
    </p>
  );
}
