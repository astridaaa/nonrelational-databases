import { VISIBILITY_LABELS } from "../formatting.js";

export default function ClubFormFields({ values, on_change }) {
  return (
    <>
      <label className="field">
        <span>Name</span>
        <input name="name" value={values.name} onChange={on_change} required />
      </label>
      <label className="field">
        <span>Description</span>
        <textarea name="description" value={values.description} onChange={on_change} rows={3} />
      </label>
      <label className="field">
        <span>Visibility</span>
        <select name="visibility" value={values.visibility} onChange={on_change}>
          {Object.keys(VISIBILITY_LABELS).map((key) => <option key={key} value={key}>{VISIBILITY_LABELS[key]}</option>)}
        </select>
      </label>
    </>
  );
}
