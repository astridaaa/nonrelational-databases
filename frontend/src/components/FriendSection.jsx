export default function FriendSection({ title, count, error_message, children }) {
  return (
    <section className="friend_section" aria-label={title}>
      <h2>{title} ({count})</h2>
      {error_message && <p className="error" role="alert">{error_message}</p>}
      {children}
    </section>
  );
}
