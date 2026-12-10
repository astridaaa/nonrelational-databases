const API_BASE_URL = "http://localhost:8000/api/v1";
const TOKEN_STORAGE_KEY = "chessgraph_token";
const LOGIN_PATH = "/auth/login";
const RECENT_CALL_LIMIT = 20;
const SERVER_NOT_REACHABLE_MESSAGE = "The server is not reachable";
const UNAUTHORIZED_STATUS = 401;

const recent_calls = [];
const recent_call_listeners = new Set();
let remembered_call_count = 0;

export function get_saved_token() {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function save_token(token) {
  localStorage.setItem(TOKEN_STORAGE_KEY, token);
}

export function clear_token() {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
}

export function get_recent_calls() {
  return [...recent_calls];
}

export function listen_to_recent_calls(on_call) {
  recent_call_listeners.add(on_call);
  return () => {
    recent_call_listeners.delete(on_call);
  };
}

function remember_call(method, path, response) {
  remembered_call_count += 1;
  const call = {
    id: remembered_call_count,
    method: method,
    path: path,
    status: response.status,
    trace: response.headers.get("X-DB-Trace"),
    cache: response.headers.get("X-Cache"),
    milliseconds: Number(response.headers.get("X-Response-Time-Ms")),
  };
  recent_calls.unshift(call);
  if (recent_calls.length > RECENT_CALL_LIMIT) {
    recent_calls.pop();
  }
  recent_call_listeners.forEach((on_call) => on_call(call));
}

function build_headers(has_body) {
  const headers = {};
  const token = get_saved_token();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (has_body) {
    headers["Content-Type"] = "application/json";
  }
  return headers;
}

function parse_answer(text) {
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

function build_error(answer, status) {
  const has_detail = answer !== null && typeof answer.detail === "string";
  const error = new Error(has_detail ? answer.detail : `The request failed with status ${status}`);
  error.status = status;
  return error;
}

function encode_body(body) {
  if (body === undefined || body instanceof FormData) {
    return body;
  }
  return JSON.stringify(body);
}

async function send_request(method, path, body) {
  const has_json_body = body !== undefined && !(body instanceof FormData);
  let response;
  try {
    response = await fetch(API_BASE_URL + path, {
      method: method,
      headers: build_headers(has_json_body),
      body: encode_body(body),
    });
  } catch {
    throw new Error(SERVER_NOT_REACHABLE_MESSAGE);
  }
  remember_call(method, path, response);
  const answer = parse_answer(await response.text());
  if (response.status === UNAUTHORIZED_STATUS && path !== LOGIN_PATH) {
    clear_token();
  }
  if (!response.ok) {
    throw build_error(answer, response.status);
  }
  return answer;
}

export function register_user(registration) {
  return send_request("POST", "/auth/register", registration);
}

export function login_user(username, password) {
  return send_request("POST", LOGIN_PATH, { username: username, password: password });
}

export function logout_user() {
  return send_request("POST", "/auth/logout");
}

export function get_my_profile() {
  return send_request("GET", "/me");
}

function build_query(values) {
  return new URLSearchParams(values).toString();
}

function build_page_query(page, page_size) {
  return build_query({ page: page, page_size: page_size });
}

function build_id_path(prefix, id, suffix) {
  return `${prefix}/${encodeURIComponent(id)}${suffix}`;
}

export function list_games(page, page_size) {
  return send_request("GET", `/games?${build_page_query(page, page_size)}`);
}

export function get_game(game_id) {
  return send_request("GET", build_id_path("/games", game_id, ""));
}

export function get_engine_evaluation(fen) {
  return send_request("GET", `/engine/evaluation?${build_query({ fen: fen })}`);
}

export function list_game_databases() {
  return send_request("GET", "/game-databases");
}

export function create_game_database(name) {
  return send_request("POST", "/game-databases", { name: name });
}

export function upload_pgn_file(database_id, file) {
  const form_data = new FormData();
  form_data.append("file", file);
  return send_request("POST", build_id_path("/game-databases", database_id, "/pgn-uploads"), form_data);
}

function build_filled_query(values) {
  const filled_values = {};
  for (const [name, value] of Object.entries(values)) {
    if (value !== "" && value !== null && value !== undefined) {
      filled_values[name] = value;
    }
  }
  return build_query(filled_values);
}

export function search_items(query, search_type, filters, page, page_size) {
  const values = { ...filters, query: query, type: search_type, page: page, page_size: page_size };
  return send_request("GET", `/search?${build_filled_query(values)}`);
}

export function get_search_suggestions(query, search_type) {
  return send_request("GET", `/search/suggestions?${build_query({ query: query, type: search_type })}`);
}

export function get_opening_explorer(fen, database_id) {
  return send_request("GET", `/openings/explorer?${build_query({ fen: fen, database_id: database_id })}`);
}

export function list_position_games(fen, database_id, page, page_size) {
  const query = build_query({ fen: fen, database_id: database_id, page: page, page_size: page_size });
  return send_request("GET", `/position-games?${query}`);
}

export function list_game_notes(game_id, page, page_size) {
  const query = build_page_query(page, page_size);
  return send_request("GET", build_id_path("/games", game_id, `/notes?${query}`));
}

export function create_note(game_id, note) {
  return send_request("POST", build_id_path("/games", game_id, "/notes"), note);
}

export function update_note(note_id, changes) {
  return send_request("PATCH", build_id_path("/notes", note_id, ""), changes);
}

export function delete_note(note_id) {
  return send_request("DELETE", build_id_path("/notes", note_id, ""));
}

export function list_comments(note_id, page, page_size) {
  const query = build_page_query(page, page_size);
  return send_request("GET", build_id_path("/notes", note_id, `/comments?${query}`));
}

export function create_comment(note_id, text) {
  return send_request("POST", build_id_path("/notes", note_id, "/comments"), { text: text });
}

export function like_note(note_id) {
  return send_request("POST", build_id_path("/notes", note_id, "/like"));
}

export function unlike_note(note_id) {
  return send_request("DELETE", build_id_path("/notes", note_id, "/like"));
}

export function list_friends(page, page_size) {
  return send_request("GET", `/friends?${build_page_query(page, page_size)}`);
}

export function remove_friend(user_id) {
  return send_request("DELETE", build_id_path("/friends", user_id, ""));
}

export function list_friend_requests() {
  return send_request("GET", "/friends/requests");
}

export function send_friend_request(user_id) {
  return send_request("POST", build_id_path("/friends/requests", user_id, ""));
}

export function accept_friend_request(user_id) {
  return send_request("POST", build_id_path("/friends/requests", user_id, "/accept"));
}

export function decline_friend_request(user_id) {
  return send_request("POST", build_id_path("/friends/requests", user_id, "/decline"));
}

export function list_friend_suggestions() {
  return send_request("GET", "/friends/suggestions");
}

export function list_mutual_friends(user_id) {
  return send_request("GET", build_id_path("/friends/mutual", user_id, ""));
}

export function list_public_clubs(page, page_size) {
  return send_request("GET", `/clubs?${build_page_query(page, page_size)}`);
}

export function list_my_clubs(page, page_size) {
  return send_request("GET", `/clubs/mine?${build_page_query(page, page_size)}`);
}

export function list_club_invitations(page, page_size) {
  return send_request("GET", `/clubs/invitations?${build_page_query(page, page_size)}`);
}

export function create_club(club) {
  return send_request("POST", "/clubs", club);
}

export function get_club(club_id) {
  return send_request("GET", build_id_path("/clubs", club_id, ""));
}

export function delete_club(club_id) {
  return send_request("DELETE", build_id_path("/clubs", club_id, ""));
}

export function list_join_requests(club_id) {
  return send_request("GET", build_id_path("/clubs", club_id, "/join-requests"));
}

export function send_join_request(club_id) {
  return send_request("POST", build_id_path("/clubs", club_id, "/join-requests"));
}

export function approve_join_request(club_id, user_id) {
  return send_request("POST", build_id_path("/clubs", club_id, build_id_path("/join-requests", user_id, "/approve")));
}

export function reject_join_request(club_id, user_id) {
  return send_request("POST", build_id_path("/clubs", club_id, build_id_path("/join-requests", user_id, "/reject")));
}

export function invite_user_to_club(club_id, user_id) {
  return send_request("POST", build_id_path("/clubs", club_id, build_id_path("/invitations", user_id, "")));
}

export function accept_club_invitation(club_id) {
  return send_request("POST", build_id_path("/clubs", club_id, "/invitations/accept"));
}

export function change_member_role(club_id, user_id, role) {
  return send_request("PATCH", build_id_path("/clubs", club_id, build_id_path("/members", user_id, "")), { role: role });
}

export function remove_club_member(club_id, user_id) {
  return send_request("DELETE", build_id_path("/clubs", club_id, build_id_path("/members", user_id, "")));
}

export function get_club_leaderboard(club_id, speed) {
  return send_request("GET", build_id_path("/clubs", club_id, `/leaderboard?${build_query({ speed: speed })}`));
}

export function get_rating_leaderboard(speed) {
  return send_request("GET", `/leaderboard?${build_query({ speed: speed })}`);
}

export function list_trending_games() {
  return send_request("GET", "/trending-games");
}

export function get_my_data() {
  return send_request("GET", "/me/export");
}

export function get_player(username) {
  return send_request("GET", build_id_path("/players", username, ""));
}

export function list_player_games(username, page, page_size) {
  return send_request("GET", build_id_path("/players", username, `/games?${build_page_query(page, page_size)}`));
}

export function get_player_statistics(username) {
  return send_request("GET", build_id_path("/players", username, "/statistics"));
}

export function get_win_rate_by_opening(player) {
  return send_request("GET", `/reports/win-rate-by-opening?${build_query({ player: player })}`);
}

export function get_rating_history(player, speed, interval) {
  return send_request("GET", `/reports/rating-history?${build_query({ player: player, speed: speed, interval: interval })}`);
}

export function get_accuracy_report(player, group_by) {
  return send_request("GET", `/reports/accuracy?${build_filled_query({ player: player, group_by: group_by })}`);
}

export function get_activity_report(metric, interval) {
  return send_request("GET", `/reports/activity?${build_query({ metric: metric, interval: interval })}`);
}

export function get_community_averages() {
  return send_request("GET", "/reports/community-averages");
}

export function get_activity_by_group(group_by) {
  return send_request("GET", `/reports/activity-by-group?${build_query({ group_by: group_by })}`);
}

export function get_game_length_report(group_by) {
  return send_request("GET", `/reports/game-length?${build_query({ group_by: group_by })}`);
}

export function get_player_path(start_player, end_player) {
  return send_request("GET", `/player-path?${build_query({ start_player: start_player, end_player: end_player })}`);
}
