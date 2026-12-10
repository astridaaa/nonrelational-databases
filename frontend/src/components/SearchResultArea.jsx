import { SEARCH_PAGE_SIZE, SEARCH_RESULT_WINDOW } from "../search_options.js";
import FacetList from "./FacetList.jsx";
import PageButtons from "./PageButtons.jsx";
import SearchResultList from "./SearchResultList.jsx";

export default function SearchResultArea({ results, error_message, is_loading, search, page, on_search, on_page_change }) {
  if (error_message) {
    return <p className="error" role="alert">{error_message}</p>;
  }
  if (results === null || results.type !== search.search_type) {
    return <p className="muted">Loading...</p>;
  }
  function choose_facet(facet_name, value) {
    const is_chosen = search.filters[facet_name] === value;
    const next_value = is_chosen ? "" : value;
    on_search({ ...search, filters: { ...search.filters, [facet_name]: next_value } });
  }
  return (
    <>
      <div className="search_layout">
        <SearchResultList results={results} is_loading={is_loading} />
        <FacetList facets={results.facets} filters={search.filters} on_choose={choose_facet} />
      </div>
      <PageButtons page={page} page_size={SEARCH_PAGE_SIZE} total={Math.min(results.total, SEARCH_RESULT_WINDOW)} on_change={on_page_change} />
    </>
  );
}
