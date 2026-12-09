export default function LeaderboardTable({ entries, empty_text, has_username }) {
  if (entries === null) {
    return <p className="muted">Loading...</p>;
  }
  if (entries.length === 0) {
    return <p className="muted">{empty_text}</p>;
  }
  return (
    <table className="leaderboard_table">
      <thead>
        <tr><th>Rank</th>{has_username && <th>Username</th>}<th>Player</th><th className="rating_cell">Rating</th></tr>
      </thead>
      <tbody>
        {entries.map((entry) => (
          <tr key={entry.rank}>
            <td>{entry.rank}</td>
            {has_username && <td>@{entry.username}</td>}
            <td>{entry.player_username}</td>
            <td className="rating_cell">{entry.rating}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
