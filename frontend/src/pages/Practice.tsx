import { useEffect, useRef, useState, type FormEvent } from "react";

import { api } from "../api/client";
import type { Feedback } from "../api/types";
import { LevelMeter, PaceMeter } from "../components/charts/Meter";
import { FeedbackView } from "../components/FeedbackView";
import { Alert, PageHeader, Spinner } from "../components/ui";
import { useLiveSession } from "../hooks/useLiveSession";
import { mmss } from "../lib/format";

type Mode = "speak" | "type" | "upload";

const FALLBACK_TOPICS = [
  "We should make public transport free",
  "We should adopt a four-day work week",
  "We should ban smartphones in schools",
];

export function Practice() {
  const [topics, setTopics] = useState<string[]>(FALLBACK_TOPICS);
  const [topic, setTopic] = useState(FALLBACK_TOPICS[0]);
  const [mode, setMode] = useState<Mode>("speak");
  const [result, setResult] = useState<{ feedback: Feedback; clientLatencyMs: number | null } | null>(null);
  const live = useLiveSession();

  useEffect(() => {
    api
      .motions()
      .then((m) => m.length && setTopics(m))
      .catch(() => undefined);
  }, []);

  const feedback = result?.feedback ?? (live.phase === "done" ? live.feedback : null);
  const latency = result ? result.clientLatencyMs : live.clientLatencyMs;
  const busy = live.phase === "connecting" || live.phase === "recording" || live.phase === "processing";

  function shuffle() {
    const others = topics.filter((t) => t !== topic);
    setTopic(others[Math.floor(Math.random() * others.length)] ?? topic);
  }

  function again() {
    setResult(null);
    live.reset();
  }

  if (feedback) {
    return (
      <div>
        <PageHeader
          title="Your feedback"
          subtitle={topic ? `Topic: ${topic}` : undefined}
          actions={
            <button type="button" className="btn-primary" onClick={again}>
              Practise again
            </button>
          }
        />
        <FeedbackView feedback={feedback} clientLatencyMs={latency} />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl">
      <PageHeader
        title="Practice"
        subtitle="Pick a topic, speak for one to three minutes, and stop when you're done."
      />

      <section className="card mb-6 p-5" aria-labelledby="topic-label">
        <label id="topic-label" htmlFor="topic" className="label">
          Topic
        </label>
        <div className="flex gap-2">
          <input
            id="topic"
            className="input"
            value={topic}
            maxLength={500}
            disabled={busy}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="What are you speaking about?"
          />
          <button type="button" className="btn-secondary shrink-0" onClick={shuffle} disabled={busy}>
            Shuffle
          </button>
        </div>
        <p className="mt-2 text-xs text-muted">
          A strong speech states its position, backs each claim with evidence and ends with a clear conclusion.
        </p>
      </section>

      <div role="tablist" aria-label="Input" className="mb-4 inline-flex rounded-lg border border-line bg-surface p-1">
        {(
          [
            ["speak", "Speak"],
            ["type", "Paste a transcript"],
            ["upload", "Upload a WAV"],
          ] as const
        ).map(([value, label]) => (
          <button
            key={value}
            role="tab"
            type="button"
            aria-selected={mode === value}
            disabled={busy}
            onClick={() => setMode(value)}
            className={`rounded-md px-3 py-1.5 text-sm font-medium ${
              mode === value ? "bg-accent-soft text-accent-strong" : "text-muted hover:text-ink"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {mode === "speak" && <SpeakPanel live={live} topic={topic} />}
      {mode === "type" && <TypePanel topic={topic} onResult={(f, ms) => setResult({ feedback: f, clientLatencyMs: ms })} />}
      {mode === "upload" && (
        <UploadPanel topic={topic} onResult={(f, ms) => setResult({ feedback: f, clientLatencyMs: ms })} />
      )}
    </div>
  );
}

function SpeakPanel({ live, topic }: { live: ReturnType<typeof useLiveSession>; topic: string }) {
  const { phase, metrics } = live;
  const recording = phase === "recording";
  const elapsed = metrics?.elapsed ?? 0;
  const remaining = live.maxSeconds ? live.maxSeconds - elapsed : null;

  return (
    <section className="card p-6" aria-label="Record">
      <div className="flex flex-col items-center gap-4 text-center">
        <p className="text-5xl font-semibold tracking-tight text-ink tabular-nums" aria-live="off">
          {mmss(elapsed)}
        </p>
        {phase === "idle" || phase === "error" ? (
          <button type="button" className="btn-primary px-6 py-3 text-base" onClick={() => live.start({ topic })}>
            <span className="size-3 rounded-full bg-current" aria-hidden="true" />
            Start speaking
          </button>
        ) : phase === "connecting" ? (
          <Spinner label="Connecting to the microphone…" />
        ) : recording ? (
          <div className="flex gap-2">
            <button type="button" className="btn-primary px-6 py-3 text-base" onClick={() => void live.stop()}>
              <span className="size-3 rounded-sm bg-current" aria-hidden="true" />
              Stop and get feedback
            </button>
            <button type="button" className="btn-ghost" onClick={live.reset}>
              Discard
            </button>
          </div>
        ) : (
          <Spinner label="Scoring your speech…" />
        )}
        {recording && remaining !== null && remaining < 60 && (
          <p className="text-sm text-warn">Recording stops automatically in {Math.max(0, Math.ceil(remaining))} s.</p>
        )}
      </div>

      {(recording || phase === "processing") && (
        <div className="mt-6 space-y-5">
          <div>
            <div className="mb-1.5 flex justify-between text-sm">
              <span className="font-medium text-ink">Microphone</span>
              <span className="text-muted">{metrics?.speaking ? "Speaking" : "Pausing"}</span>
            </div>
            <LevelMeter level={live.level} active={recording} />
          </div>
          <PaceMeter wpm={metrics?.est_wpm ?? null} />
          <div>
            <p className="mb-1 text-sm font-medium text-ink">Live transcript</p>
            <p className="min-h-12 rounded-lg bg-sunken p-3 text-sm text-muted" aria-live="polite">
              {live.partial || "Your words will appear here as you speak…"}
            </p>
          </div>
          {live.transcriber && <p className="text-xs text-muted">Transcribing with {live.transcriber}</p>}
        </div>
      )}

      <div className="mt-4 space-y-2">
        {live.warning && <Alert tone="warn">{live.warning}</Alert>}
        {live.error && <Alert>{live.error}</Alert>}
      </div>
      {phase === "idle" && (
        <p className="mt-6 text-center text-xs text-muted">
          Audio streams to SpeechForge while you talk and isn't stored. Only the transcript and scores are saved.
        </p>
      )}
    </section>
  );
}

function TypePanel({ topic, onResult }: { topic: string; onResult: (f: Feedback, ms: number) => void }) {
  const [text, setText] = useState("");
  const [minutes, setMinutes] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const t0 = performance.now();
    try {
      const mins = parseFloat(minutes);
      const fb = await api.scoreText({
        transcript: text,
        topic: topic || null,
        duration_s: Number.isFinite(mins) && mins > 0 ? mins * 60 : null,
      });
      onResult(fb, Math.round(performance.now() - t0));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Scoring failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="card space-y-4 p-6" onSubmit={submit}>
      <div>
        <label htmlFor="transcript" className="label">
          Transcript
        </label>
        <textarea
          id="transcript"
          className="input min-h-48 leading-6"
          required
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Paste or type your speech exactly as spoken, including any um, uh or like."
        />
      </div>
      <div className="max-w-48">
        <label htmlFor="minutes" className="label">
          How long did it take? <span className="font-normal text-muted">(optional)</span>
        </label>
        <input
          id="minutes"
          className="input"
          inputMode="decimal"
          placeholder="Minutes, e.g. 2.5"
          value={minutes}
          onChange={(e) => setMinutes(e.target.value)}
        />
      </div>
      {error && <Alert>{error}</Alert>}
      <button type="submit" className="btn-primary" disabled={busy || !text.trim()}>
        {busy ? "Scoring…" : "Score my speech"}
      </button>
    </form>
  );
}

function UploadPanel({ topic, onResult }: { topic: string; onResult: (f: Feedback, ms: number) => void }) {
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const input = useRef<HTMLInputElement>(null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const file = input.current?.files?.[0];
    if (!file) return;
    setBusy(true);
    setError(null);
    const t0 = performance.now();
    try {
      onResult(await api.uploadWav(file, topic), Math.round(performance.now() - t0));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="card space-y-4 p-6" onSubmit={submit}>
      <div>
        <label htmlFor="wav" className="label">
          Recording
        </label>
        <input id="wav" ref={input} type="file" accept=".wav,audio/wav" required className="text-sm text-muted" />
        <p className="mt-1 text-xs text-muted">WAV, up to 6 minutes and 25 MB.</p>
      </div>
      {error && <Alert>{error}</Alert>}
      <button type="submit" className="btn-primary" disabled={busy}>
        {busy ? "Transcribing and scoring…" : "Score recording"}
      </button>
    </form>
  );
}
