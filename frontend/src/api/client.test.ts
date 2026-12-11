import { describe, expect, it } from "vitest";

import { mockFetch } from "../test/utils";
import { ApiError, api, errorMessage, setUnauthorizedHandler, tokenStore, wsUrl } from "./client";

describe("errorMessage", () => {
  it("reads string details", () => {
    expect(errorMessage({ detail: "Email already registered" }, "x")).toBe("Email already registered");
  });
  it("reads the first validation error with its field", () => {
    const body = { detail: [{ loc: ["body", "password"], msg: "String should have at least 8 characters" }] };
    expect(errorMessage(body, "x")).toBe("password: String should have at least 8 characters");
  });
  it("falls back", () => {
    expect(errorMessage(null, "fallback")).toBe("fallback");
  });
});

describe("wsUrl", () => {
  it("maps http to ws and https to wss and adds the token", () => {
    expect(wsUrl("/ws/live", "abc", "http://localhost:5173")).toBe("ws://localhost:5173/ws/live?token=abc");
    expect(wsUrl("/ws/debate/1", "a b", "https://speechforge.example")).toBe(
      "wss://speechforge.example/ws/debate/1?token=a+b",
    );
  });
});

describe("request", () => {
  it("sends the bearer token and JSON body", async () => {
    tokenStore.set("tok");
    const fetchMock = mockFetch({ "POST /api/score": { overall: 80 } });
    await api.scoreText({ transcript: "Hello there." });
    const [, init] = fetchMock.mock.calls[0];
    const headers = new Headers(init?.headers);
    expect(headers.get("Authorization")).toBe("Bearer tok");
    expect(headers.get("Content-Type")).toBe("application/json");
    expect(JSON.parse(String(init?.body))).toEqual({ transcript: "Hello there." });
  });

  it("raises ApiError and calls the unauthorized handler on 401", async () => {
    tokenStore.set("expired");
    let called = false;
    setUnauthorizedHandler(() => (called = true));
    mockFetch({ "GET /api/auth/me": () => new Response(JSON.stringify({ detail: "Invalid token" }), { status: 401 }) });
    await expect(api.me()).rejects.toMatchObject({ status: 401, message: "Invalid token" });
    expect(called).toBe(true);
    setUnauthorizedHandler(null);
  });

  it("reports network failures clearly", async () => {
    mockFetch({});
    globalThis.fetch = (() => Promise.reject(new TypeError("fail"))) as typeof fetch;
    const err = await api.health().catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect((err as ApiError).status).toBe(0);
  });

  it("builds session list query strings", async () => {
    const fetchMock = mockFetch({ "GET /api/sessions": [] });
    await api.sessions({ limit: 10, mode: "debate" });
    expect(String(fetchMock.mock.calls[0][0])).toBe("/api/sessions?limit=10&mode=debate");
  });
});
