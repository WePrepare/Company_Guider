/**
 * Topic frequencies as RAW COUNTS, never percentages.
 *
 * At n = 11 a percentage fabricates precision we do not have, and students read
 * "70%" as a property of the company rather than of our sample (M15 §8).
 */

import type { RenderedClaim } from "../types";

interface TopicCount {
  topic: string;
  count: number;
}

export function topicCounts(claims: RenderedClaim[]): TopicCount[] {
  const counts = new Map<string, number>();
  for (const claim of claims) {
    const topic = claim.structured?.topic;
    if (typeof topic === "string") {
      counts.set(topic, (counts.get(topic) ?? 0) + Math.max(claim.corroboration_count, 1));
    }
  }
  return [...counts.entries()]
    .map(([topic, count]) => ({ topic, count }))
    .sort((a, b) => b.count - a.count);
}

export function TopicFrequencyBars({ claims }: { claims: RenderedClaim[] }) {
  const rows = topicCounts(claims);
  if (rows.length === 0) return null;
  const max = rows[0].count;

  return (
    <ul className="space-y-1">
      {rows.map((r) => (
        <li key={r.topic} className="flex items-center gap-2">
          <span className="w-32 shrink-0 text-sm text-ink capitalize">{r.topic}</span>
          <span className="h-2 flex-1 overflow-hidden rounded-full bg-line/60">
            <span
              className="block h-full rounded-full bg-brand"
              style={{ width: `${(r.count / max) * 100}%` }}
            />
          </span>
          <span className="tabular w-20 shrink-0 text-right text-xs text-ink-soft">
            {r.count} {r.count === 1 ? "report" : "reports"}
          </span>
        </li>
      ))}
    </ul>
  );
}
