import { useCallback, useEffect, useRef, useState } from "react";

import { tokenStore, wsUrl } from "../api/client";
import type { Debate, DebateServerMsg, Feedback, MetricsMsg, Verdict } from "../api/types";
import { MicError, MicStreamer } from "../audio/recorder";
import { closeReason } from "./useLiveSession";

export type DebatePhase =
  | "connecting"
  | "your_turn"
  | "starting_mic"
  | "recording"
  | "processing"
  | "agent"
  | "judging"
  | "finished"
  | "error";

export interface DebateEntry {
  speaker: "user" | "agent";
  round: number;
  text: string;
  feedback?: Feedback;
}

export interface DebateView {
  phase: DebatePhase;
  round: number;
  rounds: number;
  roundName: string;
  entries: DebateEntry[];
  agentDraft: string;
  agentTool: string | null;
  verdict: Verdict | null;
  level: number;
  metrics: MetricsMsg | null;
  partial: string;
  error: string | null;
  notice: string | null;
}

export function speak(text: string) {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.rate = 1.05;
  window.speechSynthesis.speak(u);
}

export function stopSpeaking() {
  if (typeof window !== "undefined" && "speechSynthesis" in window) window.speechSynthesis.cancel();
}

function fromDebate(debate: Debate): Pick<DebateView, "entries" | "verdict" | "rounds"> {
  return {
    rounds: debate.rounds,
    verdict: debate.verdict,
    entries: [...debate.turns].sort((a, b) => a.idx - b.idx).map((t) => ({ speaker: t.speaker, round: t.round, text: t.text })),
  };
}

/** Drives WS /ws/debate/{id}: alternating user turns (audio or text) and streamed agent rebuttals. */
export function useDebate(debate: Debate | null, { readAloud }: { readAloud: boolean }) {
  const [view, setView] = useState<DebateView>({
    phase: "connecting",
    round: 1,
    rounds: 3,
    roundName: "",
    entries: [],
    agentDraft: "",
    agentTool: null,
    verdict: null,
    level: 0,
    metrics: null,
    partial: "",
    error: null,
    notice: null,
  });
  const wsRef = useRef<WebSocket | null>(null);
  const micRef = useRef<MicStreamer | null>(null);
  const phaseRef = useRef<DebatePhase>("connecting");
  const readAloudRef = useRef(readAloud);

  useEffect(() => {
    readAloudRef.current = readAloud;
    if (!readAloud) stopSpeaking();
  }, [readAloud]);

  const patch = useCallback((p: Partial<DebateView> | ((v: DebateView) => Partial<DebateView>)) => {
    setView((v) => {
      const next = { ...v, ...(typeof p === "function" ? p(v) : p) };
      phaseRef.current = next.phase;
      return next;
    });
  }, []);

  const releaseMic = useCallback(() => {
    micRef.current?.release();
    micRef.current = null;
  }, []);

  const send = useCallback((msg: object) => {
    const ws = wsRef.current;
    if (ws?.readyState === WebSocket.OPEN) ws.send(JSON.stringify(msg));
  }, []);

  useEffect(() => {
    if (!debate) return;
    const initial = fromDebate(debate);
    if (debate.status === "finished") {
      patch({ ...initial, phase: "finished", round: debate.rounds });
      return;
    }
    patch({ ...initial, phase: "connecting" });
    const token = tokenStore.get();
    if (!token) {
      patch({ phase: "error", error: "You're signed out. Sign in again to continue." });
      return;
    }
    const ws = new WebSocket(wsUrl(`/ws/debate/${debate.id}`, token));
    ws.binaryType = "arraybuffer";
    wsRef.current = ws;

    ws.onmessage = async (ev: MessageEvent<string>) => {
      if (wsRef.current !== ws) return;
      const msg = JSON.parse(ev.data) as DebateServerMsg;
      switch (msg.type) {
        case "debate_state":
          patch({
            phase: "your_turn",
            round: msg.round,
            rounds: msg.rounds,
            roundName: msg.round_name,
            metrics: null,
            partial: "",
            level: 0,
          });
          break;
        case "ready": {
          const mic = new MicStreamer();
          micRef.current = mic;
          try {
            await mic.start({
              onChunk: (pcm) => ws.readyState === WebSocket.OPEN && ws.send(pcm),
              onLevel: (level) => setView((v) => (v.phase === "recording" ? { ...v, level } : v)),
            });
            patch({ phase: "recording", notice: null });
          } catch (err) {
            releaseMic();
            send({ type: "cancel" });
            patch({
              phase: "your_turn",
              notice: err instanceof MicError ? `${err.message} You can type your speech instead.` : "Couldn't start the microphone.",
            });
          }
          break;
        }
        case "metrics":
          patch({ metrics: msg });
          break;
        case "partial":
          patch({ partial: msg.text });
          break;
        case "processing":
          await micRef.current?.stop();
          micRef.current = null;
          patch({ phase: "processing", level: 0 });
          break;
        case "user_turn":
          patch((v) => ({
            phase: "agent",
            entries: [...v.entries, { speaker: "user", round: msg.round, text: msg.feedback.transcript, feedback: msg.feedback }],
          }));
          break;
        case "agent_start":
          patch({ phase: "agent", agentDraft: "", agentTool: null });
          break;
        case "agent_tool":
          patch({ agentTool: msg.name });
          break;
        case "agent_delta":
          patch((v) => ({ agentDraft: v.agentDraft + msg.text }));
          break;
        case "agent_done":
          patch((v) => ({
            agentDraft: "",
            agentTool: null,
            entries: [...v.entries, { speaker: "agent", round: msg.round, text: msg.text }],
          }));
          if (readAloudRef.current) speak(msg.text);
          break;
        case "judging":
          patch({ phase: "judging" });
          break;
        case "verdict":
          patch({ phase: "finished", verdict: msg.verdict });
          break;
        case "warning":
          patch({ notice: msg.message });
          break;
        case "error":
          // Turn-level problems keep the debate going; the server re-sends debate_state or closes.
          releaseMic();
          patch({ notice: msg.message, phase: phaseRef.current === "agent" ? "agent" : "your_turn" });
          break;
      }
    };
    ws.onclose = (ev) => {
      if (wsRef.current !== ws) return;
      wsRef.current = null;
      releaseMic();
      if (phaseRef.current !== "finished") patch((v) => ({ phase: "error", error: v.notice ?? closeReason(ev.code) }));
    };

    return () => {
      wsRef.current = null;
      releaseMic();
      stopSpeaking();
      ws.close();
    };
  }, [debate, patch, releaseMic, send]);

  const startSpeaking = useCallback(() => {
    stopSpeaking();
    patch({ phase: "starting_mic", notice: null, partial: "", metrics: null });
    send({ type: "start_turn" });
  }, [patch, send]);

  const finishSpeaking = useCallback(async () => {
    const mic = micRef.current;
    micRef.current = null;
    patch({ phase: "processing", level: 0 });
    if (mic) await mic.stop();
    send({ type: "stop" });
  }, [patch, send]);

  const cancelSpeaking = useCallback(() => {
    releaseMic();
    send({ type: "cancel" });
    patch({ phase: "your_turn", level: 0 });
  }, [patch, releaseMic, send]);

  const submitText = useCallback(
    (text: string) => {
      stopSpeaking();
      patch({ phase: "processing", notice: null });
      send({ type: "text_turn", text });
    },
    [patch, send],
  );

  return { ...view, startSpeaking, finishSpeaking, cancelSpeaking, submitText };
}
