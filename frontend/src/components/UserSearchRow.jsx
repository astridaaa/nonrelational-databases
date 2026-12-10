import HighlightedText from "./HighlightedText.jsx";

export default function UserSearchRow({ user }) {
  return (
    <li className="search_row">
      <strong><HighlightedText text={user.display_name} highlights={user.highlights} field_name="display_name" /></strong>
      <span className="muted"> @<HighlightedText text={user.username} highlights={user.highlights} field_name="username" /></span>
    </li>
  );
}
