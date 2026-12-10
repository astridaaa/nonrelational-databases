import { FIELD_LABELS } from "../search_options.js";
import HighlightedText from "./HighlightedText.jsx";

export default function MatchedFields({ highlights }) {
  const field_names = Object.keys(highlights);
  if (field_names.length === 0) {
    return null;
  }
  return (
    <p className="search_matches">
      {field_names.map((field_name) => (
        <span key={field_name} className="search_match">
          {FIELD_LABELS[field_name] || field_name}: <HighlightedText text="" highlights={highlights} field_name={field_name} />
        </span>
      ))}
    </p>
  );
}
