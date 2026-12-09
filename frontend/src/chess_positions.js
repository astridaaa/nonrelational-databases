import { Chess } from "chess.js";

export function build_positions(moves) {
  const chess = new Chess();
  const fens = [chess.fen()];
  for (let index = 0; index < moves.length; index += 1) {
    try {
      chess.move(moves[index]);
    } catch {
      return { fens: fens, illegal_ply: index + 1 };
    }
    fens.push(chess.fen());
  }
  return { fens: fens, illegal_ply: null };
}

export function read_side_to_move(fen) {
  return fen.split(" ")[1];
}
