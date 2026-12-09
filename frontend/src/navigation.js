export const LOGIN_PAGE = "login";
export const HOME_PAGE = "home";

const HASH_PREFIX = "#/";

export function read_hash_page_name() {
  return window.location.hash.replace(HASH_PREFIX, "");
}

export function go_to_page(page_name) {
  window.location.hash = HASH_PREFIX + page_name;
}

export function show_page_in_address_bar(page_name) {
  if (window.location.hash !== HASH_PREFIX + page_name) {
    window.location.replace(HASH_PREFIX + page_name);
  }
}

export function listen_to_hash_changes(on_change) {
  function handle_hash_change() {
    on_change(read_hash_page_name());
  }
  window.addEventListener("hashchange", handle_hash_change);
  return () => window.removeEventListener("hashchange", handle_hash_change);
}
