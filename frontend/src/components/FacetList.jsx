import { useEffect, useState } from "react";
import { list_game_databases } from "../api.js";
import { load_while_shown } from "../loading.js";
import { FACET_LABELS } from "../search_options.js";

const DATABASE_FACET_NAME = "database_id";

function build_database_names(answer) {
  const database_names = {};
  for (const game_database of answer.items) {
    database_names[game_database.id] = game_database.name;
  }
  return database_names;
}

function load_database_names(set_database_names) {
  const send_request = () => list_game_databases().then(build_database_names);
  return load_while_shown(send_request, set_database_names, () => set_database_names({}));
}

function read_facet_text(facet_name, value, database_names) {
  if (facet_name !== DATABASE_FACET_NAME) {
    return value;
  }
  return database_names[value] || value;
}

function FacetGroup({ facet_name, values, chosen_value, database_names, on_choose }) {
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
              {read_facet_text(facet_name, facet.value, database_names)} <span className="facet_count">{facet.count}</span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function FacetList({ facets, filters, on_choose }) {
  const [database_names, set_database_names] = useState({});
  useEffect(() => load_database_names(set_database_names), []);
  if (!facets) {
    return null;
  }
  return (
    <aside className="facet_list" aria-label="Facet counts">
      {Object.keys(FACET_LABELS).map((facet_name) => (
        <FacetGroup key={facet_name} facet_name={facet_name} values={facets[facet_name]} chosen_value={filters[facet_name]} database_names={database_names} on_choose={on_choose} />
      ))}
    </aside>
  );
}
