import { CLUB_PAGE, build_page_hash } from "../navigation.js";
import HighlightedText from "./HighlightedText.jsx";

export default function ClubSearchRow({ club }) {
  return (
    <li className="search_row">
      <a className="club_name" href={build_page_hash(CLUB_PAGE, club.id)}>
        <HighlightedText text={club.name} highlights={club.highlights} field_name="name" />
      </a>
      {club.description && (
        <span className="search_detail">
          <HighlightedText text={club.description} highlights={club.highlights} field_name="description" />
        </span>
      )}
    </li>
  );
}
