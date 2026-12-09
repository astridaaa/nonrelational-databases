export default function LeaderboardTable({ entries }) {
  if (entries === null) {
    return <p className="muted">Loading...</p>;
  }
  if (entries.length === 0) {
    return <p className="muted">No members with a rating for this speed.</p>;
  }
  return (
    <table className="leaderboard_table">
      <thead>
        <tr><th>Rank</th><th>Username</th><th>Player</th><th>Rating</th></tr>
      </thead>
      <tbody>
        {entries.map((entry) => (
          <tr key={entry.user_id}>
            <td>{entry.rank}</td>
            <td>@{entry.username}</td>
            <td>{entry.player_username}</td>
            <td>{entry.rating}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
