export default function SuggestionList({ suggestions, on_choose }) {
  if (suggestions.length === 0) {
    return null;
  }
  return (
    <ul className="suggestion_list" aria-label="Suggestions">
      {suggestions.map((name) => (
        <li key={name}>
          <button type="button" className="suggestion_button" onClick={() => on_choose(name)}>{name}</button>
        </li>
      ))}
    </ul>
  );
}
