export default function FilterInput({ label, type, value, on_change, extra }) {
  return (
    <label className="inline_field">
      {label}
      <input className="filter_input" type={type} value={value} onChange={(event) => on_change(event.target.value)} {...extra} />
    </label>
  );
}
