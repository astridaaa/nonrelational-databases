import { POLICY_LABELS } from "../formatting.js";

export default function NoteFormFields({ is_new_note, values, on_change }) {
  return (
    <>
      <textarea aria-label="Note text" value={values.text} onChange={(event) => on_change("text", event.target.value)} rows={3} required />
      {is_new_note && (
        <label className="checkbox_field">
          <input type="checkbox" checked={values.is_attached} onChange={(event) => on_change("is_attached", event.target.checked)} />
          Attach to the current position
        </label>
      )}
      <label className="inline_field">
        Who may comment
        <select value={values.policy} onChange={(event) => on_change("policy", event.target.value)}>
          {is_new_note && <option value="">My default</option>}
          {Object.keys(POLICY_LABELS).map((key) => <option key={key} value={key}>{POLICY_LABELS[key]}</option>)}
        </select>
      </label>
    </>
  );
}
