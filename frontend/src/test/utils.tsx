import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import { MemoryRouter } from "react-router";
import { vi } from "vitest";

import { AuthProvider } from "../lib/AuthProvider";

export const USER = { id: "u1", email: "ada@example.com", display_name: "Ada Lovelace", created_at: "2026-12-01T10:00:00Z" };

type Handler = (init: RequestInit | undefined, url: URL) => unknown;

/** Stub fetch with a map of "METHOD /path" -> handler (return value is the JSON body, or a Response). */
export function mockFetch(routes: Record<string, Handler | unknown>) {
  const fn = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(String(input), "http://localhost");
    const key = `${(init?.method ?? "GET").toUpperCase()} ${url.pathname}`;
    if (!(key in routes)) return new Response(JSON.stringify({ detail: `no mock for ${key}` }), { status: 404 });
    const route = routes[key];
    const body = typeof route === "function" ? (route as Handler)(init, url) : route;
    if (body instanceof Response) return body;
    return new Response(JSON.stringify(body), { status: 200, headers: { "Content-Type": "application/json" } });
  });
  vi.stubGlobal("fetch", fn);
  return fn;
}

export function renderApp(ui: ReactElement, { route = "/", token }: { route?: string; token?: string } = {}) {
  if (token) localStorage.setItem("speechforge.token", token);
  return render(
    <MemoryRouter initialEntries={[route]}>
      <AuthProvider>{ui}</AuthProvider>
    </MemoryRouter>,
  );
}
