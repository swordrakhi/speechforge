import { useCallback, useEffect, useRef, useState } from "react";

import { tokenStore, wsUrl } from "../api/client";
import type { Feedback, LiveServerMsg, MetricsMsg } from "../api/types";
import { MicError, MicStreamer } from "../audio/recorder";

export type LivePhase = "idle" | "connecting" | "recording" | "processing" | "done" | "error";

export interface LiveState {
  phase: LivePhase;
  level: number;
  metrics: MetricsMsg | null;
  partial: string;
  transcriber: string | null;
  maxSeconds: number | null;
  warning: string | null;
  error: string | null;
  feedback: Feedback | null;
  /** Stop click -> feedback rendered, measured in the browser (includes the network). */
  clientLatencyMs: number | null;
}

const INITIAL: LiveState = {
  phase: "idle",
  level: 0,
  metrics: null,
  partial: "",
  transcriber: null,
  maxSeconds: null,
  warning: null,
  error: null,
  feedback: null,
  clientLatencyMs: null,
};

export function closeReason(code: number): string {
  if (code === 4401) return "Your session expired. Sign in again to keep practising.";
  if (code === 1011) return "The server hit a problem with this recording. Please try again.";
  return "Lost the connection to SpeechForge. Check your network and try again.";
}

/** Drives WS /ws/live: start -> stream 1 s PCM chunks -> stop -> feedback. */
export function useLiveSession() {
  const [state, setState] = useState<LiveState>(INITIAL);
  const phaseRef = useRef<LivePhase>("idle");
  const wsRef = useRef<WebSocket | null>(null);
  const micRef = useRef<MicStreamer | null>(null);
  const stopAtRef = useRef<number | null>(null);

  const update = useCallback((patch: Partial<LiveState>) => {
    if (patch.phase) phaseRef.current = patch.phase;
    setState((s) => ({ ...s, ...patch }));
  }, []);

  const teardown = useCallback(() => {
    micRef.current?.release();
    micRef.current = null;
    const ws = wsRef.current;
    wsRef.current = null;
    if (ws && ws.readyState <= WebSocket.OPEN) ws.close();
  }, []);

  const fail = useCallback(
    (message: string) => {
      teardown();
      update({ phase: "error", error: message, level: 0 });
    },
    [teardown, update],
  );

  const stopMic = useCallback(async () => {
    const mic = micRef.current;
    micRef.current = null;
    if (mic) await mic.stop();
  }, []);

  const start = useCallback(
    (opts: { topic?: string } = {}) => {
      const token = tokenStore.get();
      if (!token) {
        fail("You're signed out. Sign in again to record.");
        return;
      }
      teardown();
      update({ ...INITIAL, phase: "connecting" });
      stopAtRef.current = null;

      const ws = new WebSocket(wsUrl("/ws/live", token));
      ws.binaryType = "arraybuffer";
      wsRef.current = ws;

      ws.onopen = () => ws.send(JSON.stringify({ type: "start", topic: opts.topic || null, language: "en" }));
      ws.onmessage = async (ev: MessageEvent<string>) => {
        if (wsRef.current !== ws) return;
        const msg = JSON.parse(ev.data) as LiveServerMsg;
        switch (msg.type) {
          case "ready": {
            const mic = new MicStreamer();
            micRef.current = mic;
            try {
              await mic.start({
                onChunk: (pcm) => ws.readyState === WebSocket.OPEN && ws.send(pcm),
                onLevel: (level) => setState((s) => (s.phase === "recording" ? { ...s, level } : s)),
              });
            } catch (err) {
              if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ type: "cancel" }));
              fail(err instanceof MicError ? err.message : "Couldn't start the microphone.");
              return;
            }
            update({ phase: "recording", transcriber: msg.transcriber, maxSeconds: msg.max_seconds });
            break;
          }
          case "metrics":
            setState((s) => ({ ...s, metrics: msg }));
            break;
          case "partial":
            setState((s) => ({ ...s, partial: msg.text }));
            break;
          case "warning":
            setState((s) => ({ ...s, warning: msg.message }));
            break;
          case "processing":
            if (stopAtRef.current === null) stopAtRef.current = performance.now(); // server-side stop (time limit)
            await stopMic();
            update({ phase: "processing", level: 0 });
            break;
          case "feedback": {
            const started = stopAtRef.current;
            update({
              phase: "done",
              feedback: msg.feedback,
              clientLatencyMs: started === null ? null : Math.round(performance.now() - started),
            });
            teardown();
            break;
          }
          case "error":
            fail(msg.message);
            break;
        }
      };
      ws.onclose = (ev) => {
        if (wsRef.current !== ws) return;
        if (phaseRef.current !== "done" && phaseRef.current !== "error") fail(closeReason(ev.code));
      };
    },
    [fail, stopMic, teardown, update],
  );

  const stop = useCallback(async () => {
    const ws = wsRef.current;
    if (!ws || phaseRef.current !== "recording") return;
    stopAtRef.current = performance.now();
    update({ phase: "processing", level: 0 });
    await stopMic(); // emits the final partial chunk before we say stop
    if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ type: "stop" }));
  }, [stopMic, update]);

  const reset = useCallback(() => {
    const ws = wsRef.current;
    if (ws?.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ type: "cancel" }));
    teardown();
    update(INITIAL);
  }, [teardown, update]);

  useEffect(() => teardown, [teardown]);

  return { ...state, start, stop, reset };
}
