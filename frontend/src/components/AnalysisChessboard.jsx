import { Chessboard } from "react-chessboard";
import { PROMOTION_PIECE } from "../analysis_moves.js";
import { read_side_to_move } from "../chess_positions.js";

function play_dropped_piece(source_square, target_square, on_move) {
  if (target_square === null) {
    return false;
  }
  return on_move({ from: source_square, to: target_square, promotion: PROMOTION_PIECE });
}

export default function AnalysisChessboard({ fen, is_flipped, on_move }) {
  const side_to_move = read_side_to_move(fen);
  const options = {
    id: "analysis_board",
    position: fen,
    boardOrientation: is_flipped ? "black" : "white",
    allowDrawingArrows: false,
    canDragPiece: ({ piece }) => piece.pieceType[0] === side_to_move,
    onPieceDrop: ({ sourceSquare, targetSquare }) => play_dropped_piece(sourceSquare, targetSquare, on_move),
  };
  return (
    <div className="game_board">
      <Chessboard options={options} />
    </div>
  );
}
