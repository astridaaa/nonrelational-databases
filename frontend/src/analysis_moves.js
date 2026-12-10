import { Chess } from "chess.js";

export const PROMOTION_PIECE = "q";

export function find_move_san(fen, move) {
  try {
    return new Chess(fen).move(move).san;
  } catch {
    return null;
  }
}

export function add_move_to_line(line, san) {
  const next_ply = line.current_ply + 1;
  if (line.moves[line.current_ply] === san) {
    return { moves: line.moves, current_ply: next_ply };
  }
  return { moves: [...line.moves.slice(0, line.current_ply), san], current_ply: next_ply };
}
