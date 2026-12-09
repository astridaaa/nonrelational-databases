import { format_player } from "../formatting.js";

function build_game_facts(game) {
  const facts = [
    ["Result", game.result],
    ["Opening", game.opening_name],
    ["ECO", game.eco_code],
    ["Date", game.played_at && game.played_at.slice(0, 10)],
    ["Speed", game.speed],
    ["Time control", game.time_control],
    ["Termination", game.termination],
    ["Views", game.view_count],
  ];
  return facts.filter((fact) => fact[1] !== null && fact[1] !== undefined);
}

export default function GameHeader({ game }) {
  return (
    <div className="game_header">
      <h1>{format_player(game.white)} – {format_player(game.black)}</h1>
      <dl className="game_facts">
        {build_game_facts(game).map((fact) => (
          <div key={fact[0]} className="game_fact">
            <dt>{fact[0]}</dt>
            <dd>{fact[1]}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
