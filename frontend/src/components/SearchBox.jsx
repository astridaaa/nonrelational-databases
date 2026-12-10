import { useState } from "react";
import { SEARCH_TYPES } from "../search_options.js";
import SearchQueryInput from "./SearchQueryInput.jsx";

export default function SearchBox({ draft, on_draft_change, on_search }) {
  const [is_closed, set_is_closed] = useState(true);

  function type_query(text) {
    set_is_closed(false);
    on_draft_change({ ...draft, query: text });
  }
  function search_for(text) {
    set_is_closed(true);
    on_search({ ...draft, query: text });
  }
  function submit_search(event) {
    event.preventDefault();
    search_for(draft.query);
  }
  return (
    <form className="search_form" role="search" onSubmit={submit_search}>
      <SearchQueryInput query={draft.query} search_type={draft.search_type} is_closed={is_closed} on_type={type_query} on_choose={search_for} />
      <select aria-label="What to search" value={draft.search_type} onChange={(event) => on_search({ ...draft, search_type: event.target.value })}>
        {SEARCH_TYPES.map((name) => <option key={name} value={name}>{name}</option>)}
      </select>
      <button type="submit">Search</button>
    </form>
  );
}
