import { PLAYER_PAGE, build_page_hash } from "../navigation.js";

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
            <td><a href={build_page_hash(PLAYER_PAGE, entry.player_username)}>{entry.player_username}</a></td>
            <td className="rating_cell">{entry.rating}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
