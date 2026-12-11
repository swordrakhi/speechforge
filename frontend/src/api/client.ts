import type {
  Debate,
  DebateCreateIn,
  Feedback,
  Health,
  ScoreTextIn,
  SessionDetail,
  SessionSummary,
  TokenOut,
  User,
} from "./types";

const TOKEN_KEY = "speechforge.token";
const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? "";

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export const tokenStore = {
  get: (): string | null => localStorage.getItem(TOKEN_KEY),
  set: (token: string) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

let onUnauthorized: (() => void) | null = null;
export function setUnauthorizedHandler(fn: (() => void) | null) {
  onUnauthorized = fn;
}

/** FastAPI errors come as {detail: string} or {detail: [{msg, loc}, ...]} (validation). */
export function errorMessage(body: unknown, fallback: string): string {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail.length > 0) {
      const first = detail[0] as { msg?: string; loc?: unknown[] };
      const field = Array.isArray(first.loc) ? first.loc[first.loc.length - 1] : undefined;
      const msg = (first.msg ?? fallback).replace(/^Value error, /, "");
      return field && field !== "body" ? `${String(field)}: ${msg}` : msg;
    }
  }
  return fallback;
}

export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = tokenStore.get();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");

  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  } catch {
    throw new ApiError(0, "Can't reach the SpeechForge server. Check your connection and try again.");
  }
  if (res.status === 204) return undefined as T;
  const body: unknown = await res.json().catch(() => null);
  if (!res.ok) {
    if (res.status === 401 && token) onUnauthorized?.();
    throw new ApiError(res.status, errorMessage(body, `Request failed (${res.status})`));
  }
  return body as T;
}

const json = (data: unknown) => JSON.stringify(data);

/** ws(s)://host/path?token=..., same origin as the page (Vite and nginx proxy /ws). */
export function wsUrl(path: string, token: string, base: string = API_BASE || window.location.origin): string {
  const url = new URL(path, base);
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  url.searchParams.set("token", token);
  return url.toString();
}

export const api = {
  health: () => request<Health>("/api/health"),

  register: (email: string, password: string, display_name: string) =>
    request<TokenOut>("/api/auth/register", { method: "POST", body: json({ email, password, display_name }) }),
  login: (email: string, password: string) =>
    request<TokenOut>("/api/auth/login", { method: "POST", body: json({ email, password }) }),
  me: () => request<User>("/api/auth/me"),

  scoreText: (body: ScoreTextIn) => request<Feedback>("/api/score", { method: "POST", body: json(body) }),
  uploadWav: (file: File, topic?: string) => {
    const form = new FormData();
    form.append("file", file);
    if (topic) form.append("topic", topic);
    return request<Feedback>("/api/sessions/upload", { method: "POST", body: form });
  },
  sessions: (params: { limit?: number; offset?: number; mode?: string } = {}) => {
    const q = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => v !== undefined && q.set(k, String(v)));
    return request<SessionSummary[]>(`/api/sessions${q.size ? `?${q}` : ""}`);
  },
  session: (id: string) => request<SessionDetail>(`/api/sessions/${id}`),
  deleteSession: (id: string) => request<void>(`/api/sessions/${id}`, { method: "DELETE" }),

  motions: () => request<string[]>("/api/debates/motions"),
  createDebate: (body: DebateCreateIn) => request<Debate>("/api/debates", { method: "POST", body: json(body) }),
  debates: () => request<Debate[]>("/api/debates"),
  debate: (id: string) => request<Debate>(`/api/debates/${id}`),
};
