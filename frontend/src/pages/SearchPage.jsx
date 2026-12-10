import { useEffect, useState } from "react";
import { search_items } from "../api.js";
import GameSearchFilters from "../components/GameSearchFilters.jsx";
import SearchBox from "../components/SearchBox.jsx";
import SearchResultArea from "../components/SearchResultArea.jsx";
import { load_while_shown } from "../loading.js";
import { EMPTY_SEARCH, SEARCH_PAGE_SIZE } from "../search_options.js";

function load_results(search, page, set_results, set_error_message, set_is_loading) {
  set_is_loading(true);
  const send_request = () => search_items(search.query, search.search_type, search.filters, page, SEARCH_PAGE_SIZE);
  const show_results = (answer) => {
    set_error_message("");
    set_results(answer);
    set_is_loading(false);
  };
  const show_error = (error) => {
    set_error_message(error.message);
    set_is_loading(false);
  };
  return load_while_shown(send_request, show_results, show_error);
}

export default function SearchPage() {
  const [draft, set_draft] = useState(EMPTY_SEARCH);
  const [search, set_search] = useState(EMPTY_SEARCH);
  const [page, set_page] = useState(1);
  const [results, set_results] = useState(null);
  const [error_message, set_error_message] = useState("");
  const [is_loading, set_is_loading] = useState(true);
  useEffect(() => load_results(search, page, set_results, set_error_message, set_is_loading), [search, page]);

  function start_search(next_search) {
    set_draft(next_search);
    set_search(next_search);
    set_page(1);
  }
  return (
    <main className="page search_page">
      <h1>Search</h1>
      <SearchBox draft={draft} on_draft_change={set_draft} on_search={start_search} />
      {draft.search_type === "games" && <GameSearchFilters draft={draft} on_draft_change={set_draft} on_search={start_search} />}
      <SearchResultArea results={results} error_message={error_message} is_loading={is_loading} search={search} page={page} on_search={start_search} on_page_change={set_page} />
    </main>
  );
}
