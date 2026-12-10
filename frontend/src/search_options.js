export const SEARCH_TYPES = ["games", "players", "users", "clubs", "notes"];

export const SEARCH_PAGE_SIZE = 20;
export const SEARCH_RESULT_WINDOW = 10000;
export const SUGGESTION_MIN_LETTERS = 2;
export const SUGGESTION_DELAY_MILLISECONDS = 300;

export const EMPTY_FILTERS = {
  database_id: "",
  result: "",
  eco_code: "",
  opening_name: "",
  speed: "",
  min_rating: "",
  max_rating: "",
  played_from: "",
  played_to: "",
};

export const EMPTY_SEARCH = { query: "", search_type: "games", filters: EMPTY_FILTERS };

export const RESULT_NAMES = ["1-0", "1/2-1/2", "0-1"];

export const FACET_LABELS = {
  database_id: "Game database",
  result: "Result",
  speed: "Speed",
  opening_name: "Opening",
};

export const FIELD_LABELS = {
  white: "White",
  black: "Black",
  opening_name: "Opening",
  username: "Username",
  display_name: "Name",
  name: "Name",
  description: "Description",
  text: "Text",
  author_username: "Author",
};

const HIGHLIGHT_MARKERS = /\[\[|\]\]/;

export function split_highlight(highlight) {
  return highlight.split(HIGHLIGHT_MARKERS).map((text, position) => ({ text: text, is_match: position % 2 === 1 }));
}

export function read_highlight(highlights, field_name) {
  const fragments = highlights[field_name];
  return fragments && fragments.length > 0 ? fragments[0] : null;
}
