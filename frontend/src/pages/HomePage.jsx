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
    </main>
  );
}
