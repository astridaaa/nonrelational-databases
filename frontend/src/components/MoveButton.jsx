export default function MoveButton({ ply, settings }) {
  const san = settings.moves[ply - 1];
  if (san === undefined) {
    return null;
  }
  const is_current = ply === settings.current_ply;
  return (
    <button
      type="button"
      className={is_current ? "move current_move" : "move"}
      aria-current={is_current ? "step" : undefined}
      disabled={ply > settings.last_ply}
      onClick={() => settings.on_change_ply(ply)}
    >
      {san}
    </button>
  );
}
