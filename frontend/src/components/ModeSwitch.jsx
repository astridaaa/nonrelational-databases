export default function ModeSwitch({ question, label, on_switch }) {
  return (
    <p className="switch_mode">
      {question} <button type="button" className="link_button" onClick={on_switch}>{label}</button>
    </p>
  );
}
