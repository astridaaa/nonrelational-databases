import { useEffect, useState } from "react";
import { get_my_profile, get_saved_token } from "./api.js";
import Header from "./components/Header.jsx";
import StartupMessage from "./components/StartupMessage.jsx";
import { HOME_PAGE, LOGIN_PAGE, listen_to_hash_changes, read_hash_page_name, show_page_in_address_bar } from "./navigation.js";
import HomePage from "./pages/HomePage.jsx";
import LoginPage from "./pages/LoginPage.jsx";

const UNAUTHORIZED_STATUS = 401;

const pages = {
  [LOGIN_PAGE]: LoginPage,
  [HOME_PAGE]: HomePage,
};

function choose_page_name(hash_page_name, current_user) {
  if (!current_user) {
    return LOGIN_PAGE;
  }
  if (hash_page_name === LOGIN_PAGE || !Object.hasOwn(pages, hash_page_name)) {
    return HOME_PAGE;
  }
  return hash_page_name;
}

function read_load_error(error) {
  return error.status === UNAUTHORIZED_STATUS ? "" : error.message;
}

function load_my_profile(set_current_user, set_load_error, set_is_loading) {
  if (!get_saved_token()) {
    return;
  }
  get_my_profile()
    .then(set_current_user)
    .catch((error) => set_load_error(read_load_error(error)))
    .finally(() => set_is_loading(false));
}

function keep_address_bar_in_step(is_ready, page_name) {
  if (is_ready) {
    show_page_in_address_bar(page_name);
  }
}

export default function App() {
  const [current_user, set_current_user] = useState(null);
  const [hash_page_name, set_hash_page_name] = useState(read_hash_page_name);
  const [is_loading, set_is_loading] = useState(() => Boolean(get_saved_token()));
  const [load_error, set_load_error] = useState("");
  const page_name = choose_page_name(hash_page_name, current_user);
  const is_ready = !is_loading && !load_error;
  const Page = pages[page_name];

  useEffect(() => listen_to_hash_changes(set_hash_page_name), []);
  useEffect(() => load_my_profile(set_current_user, set_load_error, set_is_loading), []);
  useEffect(() => keep_address_bar_in_step(is_ready, page_name), [is_ready, page_name, hash_page_name]);

  if (!is_ready) {
    return <StartupMessage message={load_error || "Loading..."} can_retry={Boolean(load_error)} />;
  }
  return (
    <div className="app">
      <Header current_user={current_user} on_logged_out={() => set_current_user(null)} />
      <Page current_user={current_user} on_logged_in={set_current_user} />
    </div>
  );
}
