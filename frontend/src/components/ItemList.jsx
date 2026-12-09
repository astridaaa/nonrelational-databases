export default function ItemList({ items, empty_text, children }) {
  if (items === null) {
    return <p className="muted">Loading...</p>;
  }
  if (items.length === 0) {
    return <p className="muted">{empty_text}</p>;
  }
  return <ul className="item_list">{children}</ul>;
}
