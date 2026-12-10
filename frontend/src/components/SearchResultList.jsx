import { format_count } from "../formatting.js";
import ClubSearchRow from "./ClubSearchRow.jsx";
import GameSearchRow from "./GameSearchRow.jsx";
import NoteSearchRow from "./NoteSearchRow.jsx";
import PlayerSearchRow from "./PlayerSearchRow.jsx";
import UserSearchRow from "./UserSearchRow.jsx";

function SearchResultRow({ search_type, item }) {
  if (search_type === "games") {
    return <GameSearchRow game={item} />;
  }
  if (search_type === "players") {
    return <PlayerSearchRow player={item} />;
  }
  if (search_type === "users") {
    return <UserSearchRow user={item} />;
  }
  if (search_type === "clubs") {
    return <ClubSearchRow club={item} />;
  }
  return <NoteSearchRow note={item} />;
}

function read_item_key(item) {
  return item.id || item.username;
}

export default function SearchResultList({ results, is_loading }) {
  return (
    <section className="search_results" aria-busy={is_loading} aria-label="Search results">
      <p className="search_total">{format_count(results.total, "result", "results")}</p>
      <ul className="search_result_list">
        {results.items.map((item) => <SearchResultRow key={read_item_key(item)} search_type={results.type} item={item} />)}
      </ul>
    </section>
  );
}
