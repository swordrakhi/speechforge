import type { Feedback } from "../api/types";

const TRANSCRIPT =
  "Um, today I argue we should ban zoos. Zoos are cruel. According to a 2019 study, captive elephants live shorter lives. In conclusion, we should ban zoos.";

export const FEEDBACK: Feedback = {
  session_id: "s1",
  overall: 72.4,
  pacing: {
    score: 81,
    wpm: 142,
    articulation_wpm: 171,
    speech_ratio: 0.83,
    long_pauses: 1,
    verdict: "good",
    estimated: false,
    prosody: {},
  },
  fillers: {
    score: 64,
    count: 1,
    per_minute: 4.4,
    by_word: { um: 1 },
    by_kind: { filled_pause: 1 },
    events: [{ start: 0, end: 2, text: "Um", kind: "filled_pause", confidence: 0.97 }],
  },
  structure: {
    score: 70,
    roles: { thesis: 1, claim: 1, evidence: 1, conclusion: 1 },
    missing: [],
    unsupported_claims: ["Zoos are cruel."],
    sentences: [
      { start: 0, end: 37, text: "Um, today I argue we should ban zoos.", role: "thesis", confidence: 0.9, supported: null },
      { start: 38, end: 53, text: "Zoos are cruel.", role: "claim", confidence: 0.8, supported: false },
      {
        start: 54,
        end: 118,
        text: "According to a 2019 study, captive elephants live shorter lives.",
        role: "evidence",
        confidence: 0.9,
        supported: null,
      },
      { start: 119, end: 153, text: "In conclusion, we should ban zoos.", role: "conclusion", confidence: 0.95, supported: null },
    ],
  },
  tips: [
    { area: "fillers", severity: "warn", message: "You said “um” once. Pause silently instead." },
    { area: "pacing", severity: "praise", message: "Your pace was right in the ideal range." },
  ],
  transcript: TRANSCRIPT,
  duration_s: 13.6,
  n_words: 26,
  transcriber: "mock",
  model_version: "speechforge-net@test",
  latency_ms: { transcription: 412.5, scoring: 38.1, total: 452.3 },
};
