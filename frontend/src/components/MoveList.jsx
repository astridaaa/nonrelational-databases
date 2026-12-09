import { useEffect } from "react";
import MoveButton from "./MoveButton.jsx";

function build_move_rows(moves) {
  const rows = [];
  for (let index = 0; index < moves.length; index += 2) {
    rows.push({ number: index / 2 + 1, white_ply: index + 1, black_ply: index + 2 });
  }
  return rows;
}

function scroll_current_move_into_list() {
  const list = document.getElementById("move_list");
  const current_move = list.querySelector(".current_move");
  if (!current_move) {
    list.scrollTop = 0;
    return;
  }
  const distance = current_move.getBoundingClientRect().top - list.getBoundingClientRect().top;
  list.scrollTop += distance - list.clientHeight / 2;
}

export default function MoveList({ moves, current_ply, last_ply, on_change_ply }) {
  useEffect(scroll_current_move_into_list, [current_ply]);
  const button_settings = { moves: moves, current_ply: current_ply, last_ply: last_ply, on_change_ply: on_change_ply };
  return (
    <ol className="move_list" id="move_list" aria-label="Moves">
      {build_move_rows(moves).map((row) => (
        <li key={row.number} className="move_row">
          <span className="move_number">{row.number}.</span>
          <MoveButton ply={row.white_ply} settings={button_settings} />
          <MoveButton ply={row.black_ply} settings={button_settings} />
        </li>
      ))}
    </ol>
  );
}
