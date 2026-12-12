import { useCallback, useEffect, useRef, useState } from "react";

import { MicError, VoiceInput, type MicFailure, type VoiceSignal } from "./mic";
import { EnergyVAD, paceVerdict } from "./vad";

export const DEMO_LIMIT_S = 60;

export type DemoResult =
  | { kind: "pace"; wpm: number; band: "slow" | "good" | "fast"; line: string }
  | { kind: "short" }
  | { kind: "unheard" };

export type DemoState =
  | { phase: "idle" }
  | { phase: "starting" }
  | { phase: "live"; elapsed: number; wpm: number | null; quiet: boolean }
  | { phase: "done"; result: DemoResult }
  | { phase: "error"; kind: MicFailure; message: string };

const bandOf = (wpm: number) => paceVerdict(wpm).band;

/**
 * The hero's "Try it" demo. The microphone is requested only from start(), which the
 * button calls. While live, `signal` holds the voice level and bands for the wave and
 * `live` is true; the pace estimate updates once a second from 1 s audio chunks.
 */
export function useVoiceDemo() {
  const [state, setState] = useState<DemoState>({ phase: "idle" });
  const [announcement, setAnnouncement] = useState("");
  const signal = useRef<VoiceSignal>({ level: 0, low: 0, mid: 0, high: 0 });
  const live = useRef(false);
  const input = useRef<VoiceInput | null>(null);
  const vad = useRef<EnergyVAD | null>(null);
  const startedAt = useRef(0);
  const lastBand = useRef<string | null>(null);
  const timer = useRef<number | null>(null);

  const read = useCallback(() => {
    if (live.current && input.current) input.current.read(signal.current);
    return signal.current;
  }, []);

  const finish = useCallback(async (reason: "stop" | "limit" | "hidden") => {
    if (!live.current) return;
    live.current = false;
    if (timer.current !== null) window.clearInterval(timer.current);
    timer.current = null;
    const mic = input.current;
    input.current = null;
    await mic?.stop();
    Object.assign(signal.current, { level: 0, low: 0, mid: 0, high: 0 });

    const v = vad.current;
    const elapsed = (performance.now() - startedAt.current) / 1000;
    let result: DemoResult;
    if (!v || elapsed < 5) result = { kind: "short" };
    else if (v.speechSeconds() < 2) result = { kind: "unheard" };
    else {
      const wpm = v.estimateWpm(DEMO_LIMIT_S, { trimSilence: true }) ?? 0;
      result = wpm > 0 ? { kind: "pace", wpm: Math.round(wpm), ...paceVerdict(wpm) } : { kind: "unheard" };
    }
    setState({ phase: "done", result });
    const lead = reason === "limit" ? "Time's up. " : reason === "hidden" ? "Stopped when you left the tab. " : "";
    setAnnouncement(lead + (result.kind === "pace" ? result.line : result.kind === "short" ? SHORT : UNHEARD));
  }, []);

  const start = useCallback(async () => {
    if (live.current) return;
    setState({ phase: "starting" });
    setAnnouncement("");
    const mic = new VoiceInput();
    const v = new EnergyVAD({ envelopeS: DEMO_LIMIT_S });
    try {
      await mic.start((samples) => {
        if (!live.current) return;
        v.feed(samples);
        const raw = v.estimateWpm();
        const wpm = raw ? Math.round(raw) : null;
        const elapsed = (performance.now() - startedAt.current) / 1000;
        const quiet = elapsed > 5 && v.speechSeconds() < 0.5;
        setState({ phase: "live", elapsed, wpm, quiet });
        if (wpm !== null && bandOf(wpm) !== lastBand.current) {
          lastBand.current = bandOf(wpm);
          setAnnouncement(`About ${wpm} words per minute, ${lastBand.current === "good" ? "in the ideal range" : `a little ${lastBand.current}`}.`);
        }
      });
    } catch (err) {
      await mic.stop();
      const e = err instanceof MicError ? err : new MicError("unavailable", "The microphone couldn't start. Try again.");
      setState({ phase: "error", kind: e.kind, message: e.message });
      setAnnouncement(e.message);
      return;
    }
    input.current = mic;
    vad.current = v;
    live.current = true;
    lastBand.current = null;
    startedAt.current = performance.now();
    setState({ phase: "live", elapsed: 0, wpm: null, quiet: false });
    setAnnouncement("Listening. Speak for ten seconds or more, then press Stop.");
    timer.current = window.setInterval(() => {
      const elapsed = (performance.now() - startedAt.current) / 1000;
      if (elapsed >= DEMO_LIMIT_S) void finish("limit");
      else setState((s) => (s.phase === "live" ? { ...s, elapsed } : s));
    }, 250);
  }, [finish]);

  const stop = useCallback(() => void finish("stop"), [finish]);
  const reset = useCallback(() => setState({ phase: "idle" }), []);

  useEffect(() => {
    const onHide = () => {
      if (document.visibilityState === "hidden") void finish("hidden");
    };
    document.addEventListener("visibilitychange", onHide);
    return () => {
      document.removeEventListener("visibilitychange", onHide);
      live.current = false;
      if (timer.current !== null) window.clearInterval(timer.current);
      void input.current?.stop();
    };
  }, [finish]);

  return { state, announcement, start, stop, reset, read, live };
}

export const SHORT = "Too short to time. Speak for at least ten seconds.";
export const UNHEARD = "Didn't catch enough speech. Speak a little louder, or move closer to the mic.";
