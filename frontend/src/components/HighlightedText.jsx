import { read_highlight, split_highlight } from "../search_options.js";

export default function HighlightedText({ text, highlights, field_name }) {
  const highlight = read_highlight(highlights, field_name);
  if (highlight === null) {
    return <>{text}</>;
  }
  return (
    <>
      {split_highlight(highlight).map((part, position) => (
        part.is_match ? <mark key={position}>{part.text}</mark> : <span key={position}>{part.text}</span>
      ))}
    </>
  );
}
