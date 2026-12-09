export const MISSING_VALUE = "—";

export const POLICY_LABELS = {
  everyone: "Everyone",
  friends: "Friends",
  friends_of_friends: "Friends of friends",
  nobody: "Nobody",
};

export function show_value(value) {
  return value === null || value === undefined ? MISSING_VALUE : value;
}

export function format_player(player) {
  if (player.rating === null) {
    return player.username;
  }
  return `${player.username} (${player.rating})`;
}

export function format_date(date_text) {
  return date_text ? date_text.slice(0, 10) : MISSING_VALUE;
}

export function format_date_time(date_text) {
  return new Date(date_text).toLocaleString();
}

export function count_moves(ply_count) {
  return Math.ceil(ply_count / 2);
}

export function format_opening(game) {
  return `${show_value(game.opening_name)}, ${show_value(game.eco_code)}`;
}
