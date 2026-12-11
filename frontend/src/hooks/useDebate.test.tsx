import { act, renderHook, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { Debate } from "../api/types";
import { FakeWS } from "../test/fakeWs";
import { FEEDBACK } from "../test/fixtures";
import { useDebate } from "./useDebate";

const DEBATE: Debate = {
  id: "d1",
  motion: "We should ban zoos",
  user_side: "proposition",
  difficulty: "medium",
  rounds: 1,
  status: "active",
  agent: "offline-sparring-partner",
  verdict: null,
  created_at: "2026-12-11T10:00:00Z",
  finished_at: null,
  turns: [],
};

const VERDICT = {
  winner: "user" as const,
  user_score: 74,
  agent_score: 70,
  summary: "Close.",
  user_strengths: ["Clear thesis"],
  user_improvements: ["More evidence"],
  best_user_moment: "Zoos are cruel.",
};

beforeEach(() => {
  vi.stubGlobal("WebSocket", FakeWS);
  localStorage.setItem("speechforge.token", "tok");
});

describe("useDebate", () => {
  it("plays a text round: user turn, streamed rebuttal, verdict", async () => {
    const speakSpy = vi.fn();
    vi.stubGlobal("speechSynthesis", { speak: speakSpy, cancel: vi.fn() });
    vi.stubGlobal("SpeechSynthesisUtterance", class { constructor(public text: string) {} });

    const { result } = renderHook(() => useDebate(DEBATE, { readAloud: true }));
    await waitFor(() => expect(FakeWS.last?.url).toBe("ws://localhost:3000/ws/debate/d1?token=tok"));
    const ws = FakeWS.last;
    await ws.server({ type: "debate_state", round: 1, rounds: 1, round_name: "closing", next: "user" });
    expect(result.current.phase).toBe("your_turn");
    expect(result.current.roundName).toBe("closing");

    act(() => result.current.submitText("Zoos are cruel."));
    expect(ws.json().at(-1)).toEqual({ type: "text_turn", text: "Zoos are cruel." });
    expect(result.current.phase).toBe("processing");

    await ws.server({ type: "user_turn", round: 1, feedback: FEEDBACK });
    await ws.server({ type: "agent_start", round: 1 });
    await ws.server({ type: "agent_tool", name: "analyze_user_argument" });
    expect(result.current.agentTool).toBe("analyze_user_argument");
    await ws.server({ type: "agent_delta", text: "You never " });
    await ws.server({ type: "agent_delta", text: "proved it." });
    expect(result.current.agentDraft).toBe("You never proved it.");
    await ws.server({ type: "agent_done", round: 1, text: "You never proved it." });
    expect(result.current.entries.map((e) => [e.speaker, e.text])).toEqual([
      ["user", FEEDBACK.transcript],
      ["agent", "You never proved it."],
    ]);
    expect(speakSpy).toHaveBeenCalledOnce();

    await ws.server({ type: "judging" });
    await ws.server({ type: "verdict", verdict: VERDICT });
    expect(result.current.phase).toBe("finished");
    expect(result.current.verdict?.user_score).toBe(74);
  });

  it("shows a finished debate without connecting", () => {
    const before = FakeWS.last;
    const finished: Debate = {
      ...DEBATE,
      status: "finished",
      verdict: VERDICT,
      turns: [
        { idx: 1, round: 1, speaker: "agent", text: "Rebuttal.", session_id: null, created_at: "" },
        { idx: 0, round: 1, speaker: "user", text: "Speech.", session_id: "s1", created_at: "" },
      ],
    };
    const { result } = renderHook(() => useDebate(finished, { readAloud: false }));
    expect(FakeWS.last).toBe(before);
    expect(result.current.phase).toBe("finished");
    expect(result.current.entries.map((e) => e.speaker)).toEqual(["user", "agent"]);
  });

  it("keeps the server's message when the socket closes on an agent failure", async () => {
    const { result } = renderHook(() => useDebate(DEBATE, { readAloud: false }));
    await waitFor(() => expect(FakeWS.last?.url).toContain("/ws/debate/d1"));
    const ws = FakeWS.last;
    await ws.server({ type: "error", message: "Debate agent unavailable: rate limited" });
    await act(async () => ws.onclose?.({ code: 1011 }));
    expect(result.current.phase).toBe("error");
    expect(result.current.error).toBe("Debate agent unavailable: rate limited");
  });
});
