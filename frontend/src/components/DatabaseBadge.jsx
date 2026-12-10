const DATABASE_LABELS = {
  mongo: "MongoDB",
  neo4j: "Neo4j",
  redis: "Redis",
  elasticsearch: "Elasticsearch",
  stockfish: "Stockfish",
};

export default function DatabaseBadge({ name, time }) {
  return <span className={`database_badge database_${name}`}>{DATABASE_LABELS[name] || name} {time}</span>;
}
