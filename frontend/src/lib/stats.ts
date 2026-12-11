import type { SessionSummary } from "../api/types";

export const mean = (xs: number[]) => (xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : null);

/** Average overall score of the latest `window` sessions vs the `window` before them. */
export function recentTrend(chronological: SessionSummary[], window = 5) {
  const scores = chronological.map((s) => s.overall).filter((v): v is number => v != null);
  const recent = mean(scores.slice(-window));
  const prior = scores.length >= 2 * window ? mean(scores.slice(-2 * window, -window)) : null;
  return { recent, delta: recent != null && prior != null ? recent - prior : null };
}
