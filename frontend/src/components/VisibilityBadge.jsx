import { VISIBILITY_LABELS } from "../formatting.js";

export default function VisibilityBadge({ visibility }) {
  return <span className={`badge visibility_${visibility}`}>{VISIBILITY_LABELS[visibility]}</span>;
}
