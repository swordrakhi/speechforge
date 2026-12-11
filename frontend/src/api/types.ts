// Mirrors backend/app/schemas.py. Keep the two in sync.

export interface User {
  id: string;
  email: string;
  display_name: string;
  created_at: string;
}

export interface TokenOut {
  access_token: string;
  token_type: "bearer";
  user: User;
}

export type FillerKind = "filled_pause" | "discourse" | "repetition" | "false_start";

export interface FillerEvent {
  start: number;
  end: number;
  text: string;
  kind: FillerKind | string;
  confidence: number;
}

export type Role = "thesis" | "claim" | "evidence" | "reasoning" | "rebuttal" | "transition" | "conclusion" | "other";

export interface Sentence {
  start: number;
  end: number;
  text: string;
  role: Role;
  confidence: number;
  supported: boolean | null;
}

export interface Pacing {
  score: number;
  wpm: number;
  articulation_wpm: number;
  speech_ratio: number;
  long_pauses: number;
  verdict: "too_slow" | "good" | "too_fast";
  estimated: boolean;
  prosody: Record<string, number>;
}

export interface Fillers {
  score: number;
  count: number;
  per_minute: number;
  by_word: Record<string, number>;
  by_kind: Record<string, number>;
  events: FillerEvent[];
}

export interface Structure {
  score: number;
  roles: Record<string, number>;
  missing: string[];
  unsupported_claims: string[];
  sentences: Sentence[];
}

export interface Tip {
  area: "pacing" | "fillers" | "structure" | "overall";
  severity: "praise" | "info" | "warn";
  message: string;
}

export interface Feedback {
  session_id: string | null;
  overall: number;
  pacing: Pacing;
  fillers: Fillers;
  structure: Structure;
  tips: Tip[];
  transcript: string;
  duration_s: number;
  n_words: number;
  transcriber: string;
  model_version: string;
  latency_ms: Record<string, number>;
}

export interface ScoreTextIn {
  transcript: string;
  duration_s?: number | null;
  topic?: string | null;
  save?: boolean;
}

export interface SessionSummary {
  id: string;
  mode: "practice" | "debate" | string;
  input_mode: "audio" | "text" | "upload" | string;
  topic: string | null;
  created_at: string;
  duration_s: number;
  overall: number | null;
  pacing_score: number | null;
  filler_score: number | null;
  structure_score: number | null;
  wpm: number | null;
  filler_count: number | null;
}

export interface SessionDetail extends SessionSummary {
  transcript: string;
  transcriber: string;
  feedback: Feedback | null;
}

export type Side = "proposition" | "opposition";
export type Difficulty = "easy" | "medium" | "hard";

export interface DebateCreateIn {
  motion: string;
  user_side: Side;
  difficulty: Difficulty;
  rounds: number;
}

export interface DebateTurn {
  idx: number;
  round: number;
  speaker: "user" | "agent";
  text: string;
  session_id: string | null;
  created_at: string;
}

export interface Verdict {
  winner: "user" | "agent" | "draw";
  user_score: number;
  agent_score: number;
  summary: string;
  user_strengths: string[];
  user_improvements: string[];
  best_user_moment: string;
  delivery?: Partial<Record<"overall" | "pacing" | "fillers" | "structure" | "filler_words", number>>;
  judge?: string;
}

export interface Debate {
  id: string;
  motion: string;
  user_side: Side;
  difficulty: Difficulty;
  rounds: number;
  status: "active" | "finished";
  agent: string;
  verdict: Verdict | null;
  created_at: string;
  finished_at: string | null;
  turns: DebateTurn[];
}

export interface Health {
  status: string;
  version: string;
  environment: string;
  database: string;
  model_version: string;
  transcriber: string;
  debate_agent: "openai" | "offline";
}

// --------------------------------------------------------------- websockets
export interface ReadyMsg {
  type: "ready";
  session_id?: string;
  transcriber: string;
  sample_rate: number;
  chunk_bytes: number;
  max_seconds: number;
}
export interface MetricsMsg {
  type: "metrics";
  elapsed: number;
  level: number;
  speaking: boolean;
  speech_ratio: number;
  est_wpm: number | null;
}
export interface PartialMsg {
  type: "partial";
  text: string;
}
export interface FeedbackMsg {
  type: "feedback";
  feedback: Feedback;
}
export interface NoticeMsg {
  type: "error" | "warning";
  message: string;
}
export type LiveServerMsg = ReadyMsg | MetricsMsg | PartialMsg | FeedbackMsg | NoticeMsg | { type: "processing" };

export type DebateServerMsg =
  | LiveServerMsg
  | { type: "debate_state"; round: number; rounds: number; round_name: string; next: "user" }
  | { type: "user_turn"; round: number; feedback: Feedback }
  | { type: "agent_start"; round: number }
  | { type: "agent_tool"; name: string }
  | { type: "agent_delta"; text: string }
  | { type: "agent_done"; round: number; text: string }
  | { type: "judging" }
  | { type: "verdict"; verdict: Verdict };
