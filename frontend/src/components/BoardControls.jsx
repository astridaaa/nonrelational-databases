export default function BoardControls({ current_ply, last_ply, on_change_ply, on_flip }) {
  const is_at_start = current_ply === 0;
  const is_at_end = current_ply === last_ply;
  return (
    <div className="board_controls">
      <button type="button" disabled={is_at_start} onClick={() => on_change_ply(0)}>First</button>
      <button type="button" disabled={is_at_start} onClick={() => on_change_ply(current_ply - 1)}>Previous</button>
      <button type="button" disabled={is_at_end} onClick={() => on_change_ply(current_ply + 1)}>Next</button>
      <button type="button" disabled={is_at_end} onClick={() => on_change_ply(last_ply)}>Last</button>
      <button type="button" className="secondary_button" onClick={on_flip}>Flip board</button>
      <span className="ply_counter">Half-move {current_ply} of {last_ply}</span>
    </div>
  );
}
