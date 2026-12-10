export default function ChoiceSelect({ label, value, choices, on_change }) {
  return (
    <label className="inline_field">
      {label}
      <select value={value} onChange={(event) => on_change(event.target.value)}>
        {choices.map((choice) => <option key={choice.value} value={choice.value}>{choice.label}</option>)}
      </select>
    </label>
  );
}
