export default function StartupMessage({ message, can_retry }) {
  return (
    <main className="card startup_message">
      <h1>ChessGraph</h1>
      <p className={can_retry ? "error" : "muted"} role="status">{message}</p>
      {can_retry && (
        <button type="button" onClick={() => window.location.reload()}>
          Try again
        </button>
      )}
    </main>
  );
}
