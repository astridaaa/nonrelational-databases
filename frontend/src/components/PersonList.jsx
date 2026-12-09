export default function PersonList({ people, empty_text, children }) {
  if (people === null) {
    return <p className="muted">Loading...</p>;
  }
  if (people.length === 0) {
    return <p className="muted">{empty_text}</p>;
  }
  return <ul className="person_list">{children}</ul>;
}
