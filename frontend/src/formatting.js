export const MISSING_VALUE = "—";

export const POLICY_LABELS = {
  everyone: "Everyone",
  friends: "Friends",
  friends_of_friends: "Friends of friends",
  nobody: "Nobody",
};

export const SPEED_NAMES = ["bullet", "blitz", "rapid", "classical"];

export const VISIBILITY_LABELS = {
  public: "Public",
  private: "Private",
};

export const ROLE_LABELS = {
  owner: "Owner",
  moderator: "Moderator",
  member: "Member",
};

export function format_count(count, singular_word, plural_word) {
  return count === 1 ? `1 ${singular_word}` : `${count} ${plural_word}`;
}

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

export function format_ply(ply) {
  if (ply === 0) {
    return "starting position";
  }
  const side = ply % 2 === 1 ? "White" : "Black";
  return `after move ${count_moves(ply)} (${side})`;
}

export function format_opening(game) {
  return `${show_value(game.opening_name)}, ${show_value(game.eco_code)}`;
}
