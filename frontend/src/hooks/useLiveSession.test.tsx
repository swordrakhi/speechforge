import { act, renderHook, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { FEEDBACK } from "../test/fixtures";
import { closeReason, useLiveSession } from "./useLiveSession";

const mic = vi.hoisted(() => ({ fail: false, handlers: null as null | { onChunk: (b: ArrayBuffer) => void } }));

vi.mock("../audio/recorder", () => {
  class MicError extends Error {
    kind = "denied";
  }
  class MicStreamer {
    async start(h: { onChunk: (b: ArrayBuffer) => void }) {
      if (mic.fail) throw new MicError("Microphone access was blocked.");
      mic.handlers = h;
    }
    async stop() {
      mic.handlers?.onChunk(new ArrayBuffer(1000)); // tail chunk
    }
    release() {}
  }
  return { MicStreamer, MicError };
});

class FakeWS {
  static OPEN = 1;
  static last: FakeWS;
  readyState = 0;
  binaryType = "blob";
  sent: (string | ArrayBuffer)[] = [];
  onopen: (() => void) | null = null;
  onmessage: ((e: { data: string }) => void) | null = null;
  onclose: ((e: { code: number }) => void) | null = null;
  constructor(readonly url: string) {
    FakeWS.last = this;
    queueMicrotask(() => {
      this.readyState = 1;
      this.onopen?.();
    });
  }
  send(data: string | ArrayBuffer) {
    this.sent.push(data);
  }
  close() {
    this.readyState = 3;
  }
  server(msg: object) {
    return act(async () => this.onmessage?.({ data: JSON.stringify(msg) }));
  }
  json() {
    return this.sent.filter((s): s is string => typeof s === "string").map((s) => JSON.parse(s));
  }
}

beforeEach(() => {
  mic.fail = false;
  mic.handlers = null;
  vi.stubGlobal("WebSocket", FakeWS);
  localStorage.setItem("speechforge.token", "tok");
});

describe("useLiveSession", () => {
  it("runs start -> ready -> audio -> stop -> feedback", async () => {
    const { result } = renderHook(() => useLiveSession());
    act(() => result.current.start({ topic: "Zoos" }));
    expect(result.current.phase).toBe("connecting");
    await waitFor(() => expect(FakeWS.last.json()).toHaveLength(1));
    const ws = FakeWS.last;
    expect(ws.url).toBe("ws://localhost:3000/ws/live?token=tok");
    expect(ws.json()[0]).toEqual({ type: "start", topic: "Zoos", language: "en" });

    await ws.server({ type: "ready", transcriber: "mock", sample_rate: 16000, chunk_bytes: 32000, max_seconds: 600 });
    expect(result.current.phase).toBe("recording");
    act(() => mic.handlers!.onChunk(new ArrayBuffer(32000)));
    await ws.server({ type: "metrics", elapsed: 1, level: 0.4, speaking: true, speech_ratio: 0.9, est_wpm: 150 });
    await ws.server({ type: "partial", text: "today I argue" });
    expect(result.current.metrics?.est_wpm).toBe(150);
    expect(result.current.partial).toBe("today I argue");

    await act(() => result.current.stop());
    expect(result.current.phase).toBe("processing");
    const binary = ws.sent.filter((s) => s instanceof ArrayBuffer) as ArrayBuffer[];
    expect(binary.map((b) => b.byteLength)).toEqual([32000, 1000]); // tail sent before stop
    expect(ws.sent[ws.sent.length - 1]).toBe(JSON.stringify({ type: "stop" }));

    await ws.server({ type: "processing" });
    await ws.server({ type: "feedback", feedback: FEEDBACK });
    expect(result.current.phase).toBe("done");
    expect(result.current.feedback?.overall).toBe(72.4);
    expect(result.current.clientLatencyMs).toBeGreaterThanOrEqual(0);
  });

  it("surfaces microphone errors and cancels the server session", async () => {
    mic.fail = true;
    const { result } = renderHook(() => useLiveSession());
    act(() => result.current.start());
    await waitFor(() => expect(FakeWS.last.json()).toHaveLength(1));
    const ws = FakeWS.last;
    await ws.server({ type: "ready", transcriber: "mock", sample_rate: 16000, chunk_bytes: 32000, max_seconds: 600 });
    expect(result.current.phase).toBe("error");
    expect(result.current.error).toMatch(/blocked/);
    expect(ws.json().at(-1)).toEqual({ type: "cancel" });
  });

  it("reports server errors and unexpected closes", async () => {
    const { result } = renderHook(() => useLiveSession());
    act(() => result.current.start());
    await waitFor(() => expect(FakeWS.last.json()).toHaveLength(1));
    await act(async () => FakeWS.last.onclose?.({ code: 4401 }));
    expect(result.current.phase).toBe("error");
    expect(result.current.error).toBe(closeReason(4401));
  });
});
