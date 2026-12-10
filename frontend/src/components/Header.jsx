import { clear_token, logout_user } from "../api.js";
import { CLUBS_PAGE, CLUB_PAGE, DATABASES_PAGE, FRIENDS_PAGE, GAMES_PAGE, GAME_PAGE, HOME_PAGE, LEADERBOARD_PAGE, LOGIN_PAGE, MY_DATA_PAGE, REPORTS_PAGE, SEARCH_PAGE, go_to_page } from "../navigation.js";

function log_out(on_logged_out) {
  logout_user()
    .catch(() => null)
    .finally(() => {
      clear_token();
      on_logged_out();
      go_to_page(LOGIN_PAGE);
    });
}

function build_link_class(link_pages, page_name) {
  return link_pages.includes(page_name) ? "current_link" : "";
}

export default function Header({ current_user, page_name, on_logged_out }) {
  return (
    <header className="header">
      <a className="brand" href="#/home">ChessGraph</a>
      <nav className="navigation">
        <a className={build_link_class([HOME_PAGE], page_name)} href="#/home">Home</a>
        <a className={build_link_class([GAMES_PAGE, GAME_PAGE], page_name)} href="#/games">Games</a>
        <a className={build_link_class([SEARCH_PAGE], page_name)} href="#/search">Search</a>
        <a className={build_link_class([DATABASES_PAGE], page_name)} href="#/databases">Databases</a>
        {current_user && <a className={build_link_class([FRIENDS_PAGE], page_name)} href="#/friends">Friends</a>}
        {current_user && <a className={build_link_class([CLUBS_PAGE, CLUB_PAGE], page_name)} href="#/clubs">Clubs</a>}
        <a className={build_link_class([LEADERBOARD_PAGE], page_name)} href="#/leaderboard">Leaderboard</a>
        <a className={build_link_class([REPORTS_PAGE], page_name)} href="#/reports">Reports</a>
        {current_user && <a className={build_link_class([MY_DATA_PAGE], page_name)} href="#/my-data">My data</a>}
      </nav>
      <div className="account">
        {current_user ? (
          <>
            <span className="display_name">{current_user.display_name}</span>
            <button type="button" className="secondary_button" onClick={() => log_out(on_logged_out)}>Log out</button>
          </>
        ) : (
          <a href="#/login">Log in</a>
        )}
      </div>
    </header>
  );
}
