export default function PageMessage({ text, is_error, children }) {
  return (
    <main className="page">
      <p className={is_error ? "error" : "muted"} role="status">{text}</p>
      {children}
    </main>
  );
}
