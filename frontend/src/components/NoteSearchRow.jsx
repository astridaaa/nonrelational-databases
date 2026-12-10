import { format_date } from "../formatting.js";
import { GAME_PAGE, build_page_hash } from "../navigation.js";
import HighlightedText from "./HighlightedText.jsx";

export default function NoteSearchRow({ note }) {
  return (
    <li className="search_row">
      <a href={build_page_hash(GAME_PAGE, note.game_id)}>
        <HighlightedText text={note.text} highlights={note.highlights} field_name="text" />
      </a>
      <span className="search_detail">
        by <HighlightedText text={note.author_username} highlights={note.highlights} field_name="author_username" /> · {format_date(note.created_at)}
      </span>
    </li>
  );
}
