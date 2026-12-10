export const LOGIN_PAGE = "login";
export const HOME_PAGE = "home";
export const GAMES_PAGE = "games";
export const GAME_PAGE = "game";
export const FRIENDS_PAGE = "friends";
export const CLUBS_PAGE = "clubs";
export const CLUB_PAGE = "club";
export const LEADERBOARD_PAGE = "leaderboard";
export const MY_DATA_PAGE = "my-data";
export const SEARCH_PAGE = "search";
export const PLAYER_PAGE = "player";
export const REPORTS_PAGE = "reports";
export const DATABASES_PAGE = "databases";

const HASH_PREFIX = "#/";

function decode_parameter(text) {
  try {
    return decodeURIComponent(text);
  } catch {
    return "";
  }
}

export function read_hash_page() {
  const parts = window.location.hash.replace(HASH_PREFIX, "").split("/");
  return { name: parts[0], parameter: decode_parameter(parts.slice(1).join("/")) };
}

function encode_parameter(parameter) {
  return String(parameter).split("/").map(encodeURIComponent).join("/");
}

export function build_page_hash(page_name, parameter) {
  if (!parameter) {
    return HASH_PREFIX + page_name;
  }
  return `${HASH_PREFIX}${page_name}/${encode_parameter(parameter)}`;
}

export function go_to_page(page_name, parameter) {
  window.location.hash = build_page_hash(page_name, parameter);
}

export function show_page_in_address_bar(page_name, parameter) {
  const page_hash = build_page_hash(page_name, parameter);
  if (window.location.hash !== page_hash) {
    window.location.replace(page_hash);
  }
}

export function listen_to_hash_changes(on_change) {
  function handle_hash_change() {
    on_change(read_hash_page());
  }
  window.addEventListener("hashchange", handle_hash_change);
  return () => window.removeEventListener("hashchange", handle_hash_change);
}
