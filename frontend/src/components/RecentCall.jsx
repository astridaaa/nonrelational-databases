import DatabaseBadge from "./DatabaseBadge.jsx";

function read_database_calls(trace) {
  if (!trace) {
    return [];
  }
  return trace.split("; ").map((part) => {
    const [name, time] = part.split("=");
    return { name: name, time: time };
  });
}

export default function RecentCall({ call }) {
  return (
    <li className="hood_call">
      <p className="hood_path">{call.method} {call.path}</p>
      <p>
        <span>Status {call.status}</span>
        <span>{call.milliseconds} ms</span>
        {read_database_calls(call.trace).map((database_call) => (
          <DatabaseBadge key={database_call.name} name={database_call.name} time={database_call.time} />
        ))}
        {call.cache && <strong>{call.cache}</strong>}
      </p>
    </li>
  );
}
