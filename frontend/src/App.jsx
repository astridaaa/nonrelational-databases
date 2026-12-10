import { useEffect, useState } from "react";
import { get_my_profile, get_saved_token } from "./api.js";
import Header from "./components/Header.jsx";
import StartupMessage from "./components/StartupMessage.jsx";
import UnderTheHoodPanel from "./components/UnderTheHoodPanel.jsx";
import {
  CLUBS_PAGE,
  CLUB_PAGE,
  DATABASES_PAGE,
  FRIENDS_PAGE,
  GAMES_PAGE,
  GAME_PAGE,
  HOME_PAGE,
  LEADERBOARD_PAGE,
  LOGIN_PAGE,
  MY_DATA_PAGE,
  PLAYER_PAGE,
  REPORTS_PAGE,
  SEARCH_PAGE,
  listen_to_hash_changes,
  read_hash_page,
  show_page_in_address_bar,
} from "./navigation.js";
import ClubPage from "./pages/ClubPage.jsx";
import ClubsPage from "./pages/ClubsPage.jsx";
import DatabasesPage from "./pages/DatabasesPage.jsx";
import FriendsPage from "./pages/FriendsPage.jsx";
import GamePage from "./pages/GamePage.jsx";
import GamesPage from "./pages/GamesPage.jsx";
import HomePage from "./pages/HomePage.jsx";
import LeaderboardPage from "./pages/LeaderboardPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import MyDataPage from "./pages/MyDataPage.jsx";
import PlayerPage from "./pages/PlayerPage.jsx";
import ReportsPage from "./pages/ReportsPage.jsx";
import SearchPage from "./pages/SearchPage.jsx";

const UNAUTHORIZED_STATUS = 401;

const pages = {
  [LOGIN_PAGE]: { component: LoginPage, needs_login: false },
  [HOME_PAGE]: { component: HomePage, needs_login: true },
  [GAMES_PAGE]: { component: GamesPage, needs_login: false },
  [GAME_PAGE]: { component: GamePage, needs_login: false },
  [FRIENDS_PAGE]: { component: FriendsPage, needs_login: true },
  [CLUBS_PAGE]: { component: ClubsPage, needs_login: true },
  [CLUB_PAGE]: { component: ClubPage, needs_login: true },
  [LEADERBOARD_PAGE]: { component: LeaderboardPage, needs_login: false },
  [MY_DATA_PAGE]: { component: MyDataPage, needs_login: true },
  [SEARCH_PAGE]: { component: SearchPage, needs_login: false },
  [PLAYER_PAGE]: { component: PlayerPage, needs_login: false },
  [REPORTS_PAGE]: { component: ReportsPage, needs_login: false },
  [DATABASES_PAGE]: { component: DatabasesPage, needs_login: false },
};

function choose_page(hash_page, current_user) {
  const name = Object.hasOwn(pages, hash_page.name) ? hash_page.name : HOME_PAGE;
  if (name === LOGIN_PAGE && current_user) {
    return { name: HOME_PAGE, parameter: "" };
  }
  if (pages[name].needs_login && !current_user) {
    return { name: LOGIN_PAGE, parameter: "" };
  }
  if (name !== hash_page.name) {
    return { name: name, parameter: "" };
  }
  return hash_page;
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

function keep_address_bar_in_step(is_ready, page) {
  if (is_ready) {
    show_page_in_address_bar(page.name, page.parameter);
  }
}

export default function App() {
  const [current_user, set_current_user] = useState(null);
  const [hash_page, set_hash_page] = useState(read_hash_page);
  const [is_loading, set_is_loading] = useState(() => Boolean(get_saved_token()));
  const [load_error, set_load_error] = useState("");
  const page = choose_page(hash_page, current_user);
  const is_ready = !is_loading && !load_error;
  const Page = pages[page.name].component;

  useEffect(() => listen_to_hash_changes(set_hash_page), []);
  useEffect(() => load_my_profile(set_current_user, set_load_error, set_is_loading), []);
  useEffect(() => keep_address_bar_in_step(is_ready, page), [is_ready, page.name, page.parameter, hash_page]);

  if (!is_ready) {
    return <StartupMessage message={load_error || "Loading..."} can_retry={Boolean(load_error)} />;
  }
  return (
    <div className="app">
      <Header current_user={current_user} page_name={page.name} on_logged_out={() => set_current_user(null)} />
      <Page key={`${page.name}/${page.parameter}`} current_user={current_user} parameter={page.parameter} on_logged_in={set_current_user} />
      <UnderTheHoodPanel />
    </div>
  );
}
