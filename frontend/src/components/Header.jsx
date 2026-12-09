import { clear_token, logout_user } from "../api.js";
import { LOGIN_PAGE, go_to_page } from "../navigation.js";

function log_out(on_logged_out) {
  logout_user()
    .catch(() => null)
    .finally(() => {
      clear_token();
      on_logged_out();
      go_to_page(LOGIN_PAGE);
    });
}

export default function Header({ current_user, on_logged_out }) {
  return (
    <header className="header">
      <a className="brand" href="#/home">ChessGraph</a>
      <nav className="navigation">
        <a href="#/home">Home</a>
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
