const API_BASE_URL = "http://localhost:8000/api/v1";
const TOKEN_STORAGE_KEY = "chessgraph_token";
const LOGIN_PATH = "/auth/login";
const RECENT_CALL_LIMIT = 20;
const SERVER_NOT_REACHABLE_MESSAGE = "The server is not reachable";
const UNAUTHORIZED_STATUS = 401;

const recent_calls = [];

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

function remember_call(method, path, response) {
  recent_calls.unshift({
    method: method,
    path: path,
    status: response.status,
    trace: response.headers.get("X-DB-Trace"),
    cache: response.headers.get("X-Cache"),
    milliseconds: Number(response.headers.get("X-Response-Time-Ms")),
  });
  if (recent_calls.length > RECENT_CALL_LIMIT) {
    recent_calls.pop();
  }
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

async function send_request(method, path, body) {
  const has_body = body !== undefined;
  let response;
  try {
    response = await fetch(API_BASE_URL + path, {
      method: method,
      headers: build_headers(has_body),
      body: has_body ? JSON.stringify(body) : undefined,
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
