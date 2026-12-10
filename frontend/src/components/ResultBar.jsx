const SMALLEST_LABELED_PERCENT = 12;

function find_percent(count, games) {
  return games === 0 ? 0 : (100 * count) / games;
}

function build_segment(name, label, count, games) {
  const percent = find_percent(count, games);
  return { name: name, label: label, percent: percent, percent_text: `${Math.round(percent)}%` };
}

function build_segments(counts, games) {
  return [
    build_segment("white", "White", counts.white_wins, games),
    build_segment("draw", "Draw", counts.draws, games),
    build_segment("black", "Black", counts.black_wins, games),
  ];
}

export default function ResultBar({ counts, games }) {
  const segments = build_segments(counts, games);
  const description = segments.map((segment) => `${segment.label} ${segment.percent_text}`).join(", ");
  return (
    <span className="result_bar" role="img" aria-label={description} title={description}>
      {segments.map((segment) => (
        <span key={segment.name} className={`result_segment result_${segment.name}`} style={{ width: `${segment.percent}%` }}>
          {segment.percent >= SMALLEST_LABELED_PERCENT ? segment.percent_text : ""}
        </span>
      ))}
    </span>
  );
}
