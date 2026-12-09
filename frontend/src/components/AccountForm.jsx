import { useState } from "react";

const EMPTY_FORM = {
  username: "",
  email: "",
  password: "",
  display_name: "",
  birth_year: "",
  country: "",
};

export default function AccountForm({ texts, is_sending, error_message, on_submit }) {
  const [form, set_form] = useState(EMPTY_FORM);

  function update_field(event) {
    set_form({ ...form, [event.target.name]: event.target.value });
  }

  function handle_submit(event) {
    event.preventDefault();
    on_submit(form);
  }

  return (
    <form className="account_form" onSubmit={handle_submit}>
      {texts.fields.map((field) => (
        <label key={field.name} className="field">
          <span>{field.label}</span>
          <input name={field.name} type={field.type} autoComplete={field.auto_complete} value={form[field.name]} onChange={update_field} required />
        </label>
      ))}
      <button type="submit" disabled={is_sending}>{is_sending ? "Please wait..." : texts.title}</button>
      {error_message && <p className="error" role="alert">{error_message}</p>}
    </form>
  );
}
