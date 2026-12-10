const INTERVAL_NAMES = ["day", "week", "month"];

export default function IntervalSelect({ interval, on_change }) {
  return (
    <label className="inline_field">
      Interval
      <select value={interval} onChange={(event) => on_change(event.target.value)}>
        {INTERVAL_NAMES.map((name) => <option key={name} value={name}>{name}</option>)}
      </select>
    </label>
  );
}
