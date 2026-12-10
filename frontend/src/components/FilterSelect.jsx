export default function FilterSelect({ label, value, names, on_change }) {
  return (
    <label className="inline_field">
      {label}
      <select value={value} onChange={(event) => on_change(event.target.value)}>
        <option value="">Any</option>
        {names.map((name) => <option key={name} value={name}>{name}</option>)}
      </select>
    </label>
  );
}
