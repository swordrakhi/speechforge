import type { Role } from "../api/types";

export function mmss(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

export function seconds(ms: number): string {
  return ms < 1000 ? `${Math.round(ms)} ms` : `${(ms / 1000).toFixed(2)} s`;
}

export function round(n: number | null | undefined, digits = 0): string {
  if (n === null || n === undefined || Number.isNaN(n)) return "–";
  return n.toLocaleString(undefined, { maximumFractionDigits: digits, minimumFractionDigits: digits });
}

export function scoreBand(score: number): string {
  if (score >= 85) return "Excellent";
  if (score >= 70) return "Strong";
  if (score >= 55) return "Developing";
  return "Needs work";
}

export const ROLE_LABEL: Record<Role, string> = {
  thesis: "Thesis",
  claim: "Claim",
  evidence: "Evidence",
  reasoning: "Reasoning",
  rebuttal: "Rebuttal",
  transition: "Transition",
  conclusion: "Conclusion",
  other: "Other",
};

export const FILLER_KIND_LABEL: Record<string, string> = {
  filled_pause: "Filled pauses (um, uh)",
  discourse: "Discourse fillers (like, you know)",
  repetition: "Repetitions",
  false_start: "False starts",
};

export function shortDate(iso: string): string {
  return new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

export function timeOnly(iso: string): string {
  return new Date(iso).toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });
}

export function dateTime(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}
