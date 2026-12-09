export default function CardSection({ title, count, error_message, children }) {
  const heading = count === undefined ? title : `${title} (${count})`;
  return (
    <section className="card_section" aria-label={title}>
      <h2>{heading}</h2>
      {error_message && <p className="error" role="alert">{error_message}</p>}
      {children}
    </section>
  );
}
