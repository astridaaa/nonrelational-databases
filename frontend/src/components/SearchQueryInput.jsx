import { useEffect, useState } from "react";
import { get_search_suggestions } from "../api.js";
import { load_while_shown } from "../loading.js";
import { SUGGESTION_DELAY_MILLISECONDS, SUGGESTION_MIN_LETTERS } from "../search_options.js";
import SuggestionList from "./SuggestionList.jsx";

const QUERY_MAX_LENGTH = 200;

function load_suggestions_after_pause(typed_text, search_type, set_suggestions) {
  if (typed_text.trim().length < SUGGESTION_MIN_LETTERS) {
    set_suggestions([]);
    return undefined;
  }
  let stop_loading = () => null;
  const send_request = () => get_search_suggestions(typed_text, search_type).then((answer) => answer.items);
  const timer = setTimeout(() => {
    stop_loading = load_while_shown(send_request, set_suggestions, () => set_suggestions([]));
  }, SUGGESTION_DELAY_MILLISECONDS);
  return () => {
    clearTimeout(timer);
    stop_loading();
  };
}

export default function SearchQueryInput({ query, search_type, is_closed, on_type, on_choose }) {
  const [suggestions, set_suggestions] = useState([]);
  const typed_text = is_closed ? "" : query;
  useEffect(() => load_suggestions_after_pause(typed_text, search_type, set_suggestions), [typed_text, search_type]);
  return (
    <div className="search_box">
      <input type="search" aria-label="Search words" placeholder="Search..." value={query} maxLength={QUERY_MAX_LENGTH} autoComplete="off" onChange={(event) => on_type(event.target.value)} />
      <SuggestionList suggestions={suggestions} on_choose={on_choose} />
    </div>
  );
}
