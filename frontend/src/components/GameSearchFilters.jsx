import { SPEED_NAMES } from "../formatting.js";
import { EMPTY_FILTERS, RESULT_NAMES } from "../search_options.js";
import DatabaseSelect from "./DatabaseSelect.jsx";
import FilterInput from "./FilterInput.jsx";
import FilterSelect from "./FilterSelect.jsx";

const ECO_CODE_INPUT = { maxLength: 3, placeholder: "B12", size: 4 };
const RATING_INPUT = { min: 0, step: 50, placeholder: "any" };

export default function GameSearchFilters({ draft, on_draft_change, on_search }) {
  const filters = draft.filters;
  function change(filter_name) {
    return (value) => on_draft_change({ ...draft, filters: { ...filters, [filter_name]: value } });
  }
  return (
    <fieldset className="search_filters">
      <legend>Filters (press Search to apply)</legend>
      <DatabaseSelect database_id={filters.database_id} on_change={change("database_id")} any_label="Any" />
      <FilterSelect label="Result" value={filters.result} names={RESULT_NAMES} on_change={change("result")} />
      <FilterSelect label="Speed" value={filters.speed} names={SPEED_NAMES} on_change={change("speed")} />
      <FilterInput label="ECO code" type="text" value={filters.eco_code} on_change={change("eco_code")} extra={ECO_CODE_INPUT} />
      <FilterInput label="Opening" type="text" value={filters.opening_name} on_change={change("opening_name")} />
      <FilterInput label="Rating from" type="number" value={filters.min_rating} on_change={change("min_rating")} extra={RATING_INPUT} />
      <FilterInput label="to" type="number" value={filters.max_rating} on_change={change("max_rating")} extra={RATING_INPUT} />
      <FilterInput label="Played from" type="date" value={filters.played_from} on_change={change("played_from")} />
      <FilterInput label="to" type="date" value={filters.played_to} on_change={change("played_to")} />
      <button type="button" className="secondary_button" onClick={() => on_search({ ...draft, filters: EMPTY_FILTERS })}>Clear filters</button>
    </fieldset>
  );
}
