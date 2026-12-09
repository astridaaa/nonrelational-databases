export default function PersonRow({ person, detail, children }) {
  return (
    <li className="person_row">
      <div className="person_name">
        <strong>{person.display_name || `@${person.username}`}</strong>
        {person.display_name && <span className="muted"> @{person.username}</span>}
        {detail && <span className="person_detail">{detail}</span>}
      </div>
      {children}
    </li>
  );
}
