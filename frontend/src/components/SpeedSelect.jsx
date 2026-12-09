import { SPEED_NAMES } from "../formatting.js";

export default function SpeedSelect({ speed, on_change }) {
  return (
    <label className="inline_field">
      Speed
      <select value={speed} onChange={(event) => on_change(event.target.value)}>
        {SPEED_NAMES.map((name) => <option key={name} value={name}>{name}</option>)}
      </select>
    </label>
  );
}
