export default function HomePage({ current_user }) {
  return (
    <main className="page">
      <h1>Welcome, {current_user.display_name}</h1>
      <dl className="profile">
        <dt>Username</dt>
        <dd>{current_user.username}</dd>
        <dt>Country</dt>
        <dd>{current_user.country}</dd>
      </dl>
      <p className="muted">The analysis board will be shown here.</p>
      <ul className="home_links">
        <li><a href="#/games">Browse games</a></li>
        <li><a href="#/friends">Friends</a></li>
        <li><a href="#/clubs">Clubs</a></li>
        <li><a href="#/leaderboard">Leaderboard</a></li>
        <li><a href="#/my-data">My data</a></li>
      </ul>
    </main>
  );
}
