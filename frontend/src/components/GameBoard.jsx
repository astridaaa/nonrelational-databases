import { Chessboard } from "react-chessboard";

export default function GameBoard({ fen, is_flipped }) {
  const options = {
    id: "game_board",
    position: fen,
    boardOrientation: is_flipped ? "black" : "white",
    allowDragging: false,
    allowDrawingArrows: false,
  };
  return (
    <div className="game_board">
      <Chessboard options={options} />
    </div>
  );
}
