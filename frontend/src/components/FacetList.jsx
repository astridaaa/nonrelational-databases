import { FACET_LABELS } from "../search_options.js";

function FacetGroup({ facet_name, values, chosen_value, on_choose }) {
  if (values.length === 0) {
    return null;
  }
  return (
    <div className="facet_group">
      <h3>{FACET_LABELS[facet_name]}</h3>
      <ul className="facet_values">
        {values.map((facet) => (
          <li key={facet.value}>
            <button type="button" className="facet_button" aria-pressed={facet.value === chosen_value} onClick={() => on_choose(facet_name, facet.value)}>
              {facet.value} <span className="facet_count">{facet.count}</span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function FacetList({ facets, filters, on_choose }) {
  if (!facets) {
    return null;
  }
  return (
    <aside className="facet_list" aria-label="Facet counts">
      {Object.keys(FACET_LABELS).map((facet_name) => (
        <FacetGroup key={facet_name} facet_name={facet_name} values={facets[facet_name]} chosen_value={filters[facet_name]} on_choose={on_choose} />
      ))}
    </aside>
  );
}
