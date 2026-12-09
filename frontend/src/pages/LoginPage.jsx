import { useState } from "react";
import { login_user, register_user, save_token } from "../api.js";
import AccountForm from "../components/AccountForm.jsx";
import { HOME_PAGE, go_to_page } from "../navigation.js";

const LOG_IN_MODE = "log_in";
const REGISTER_MODE = "register";

const USERNAME_FIELD = { name: "username", label: "Username", type: "text", auto_complete: "username" };

const MODES = {
  [LOG_IN_MODE]: {
    title: "Log in",
    question: "No account yet?",
    other_mode: REGISTER_MODE,
    fields: [USERNAME_FIELD, { name: "password", label: "Password", type: "password", auto_complete: "current-password" }],
  },
  [REGISTER_MODE]: {
    title: "Register",
    question: "Already have an account?",
    other_mode: LOG_IN_MODE,
    fields: [
      USERNAME_FIELD,
      { name: "email", label: "Email", type: "email", auto_complete: "email" },
      { name: "password", label: "Password (8 to 72 characters)", type: "password", auto_complete: "new-password" },
      { name: "display_name", label: "Display name", type: "text", auto_complete: "name" },
      { name: "birth_year", label: "Birth year", type: "number", auto_complete: "bday-year" },
      { name: "country", label: "Country (2 letters, for example LT)", type: "text", auto_complete: "country" },
    ],
  },
};

function build_registration(form) {
  return { ...form, birth_year: Number(form.birth_year), country: form.country.toUpperCase() };
}

function send_account_form(mode, form) {
  if (mode === REGISTER_MODE) {
    return register_user(build_registration(form));
  }
  return login_user(form.username, form.password);
}

function finish_login(answer, on_logged_in) {
  save_token(answer.token);
  on_logged_in(answer.user);
  go_to_page(HOME_PAGE);
}

export default function LoginPage({ on_logged_in }) {
  const [mode, set_mode] = useState(LOG_IN_MODE);
  const [error_message, set_error_message] = useState("");
  const [is_sending, set_is_sending] = useState(false);
  const texts = MODES[mode];

  function switch_mode() {
    set_mode(texts.other_mode);
    set_error_message("");
  }

  function handle_submit(form) {
    set_is_sending(true);
    set_error_message("");
    send_account_form(mode, form)
      .then((answer) => finish_login(answer, on_logged_in))
      .catch((error) => set_error_message(error.message))
      .finally(() => set_is_sending(false));
  }

  return (
    <main className="card">
      <h1>{texts.title}</h1>
      <AccountForm texts={texts} is_sending={is_sending} error_message={error_message} on_submit={handle_submit} />
      <p className="switch_mode">
        {texts.question} <button type="button" className="link_button" onClick={switch_mode}>{MODES[texts.other_mode].title}</button>
      </p>
    </main>
  );
}
