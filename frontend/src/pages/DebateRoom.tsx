import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router";

import { api } from "../api/client";
import type { Debate, Feedback, Verdict } from "../api/types";
import { LevelMeter, PaceMeter } from "../components/charts/Meter";
import { Alert, Spinner } from "../components/ui";
import { useDebate, type DebateEntry } from "../hooks/useDebate";
import { mmss } from "../lib/format";

const TOOL_LABEL: Record<string, string> = {
  analyze_user_argument: "Analysing your argument",
  get_debate_state: "Reviewing the debate so far",
};

export function DebateRoom() {
  const { id = "" } = useParams();
  const [debate, setDebate] = useState<Debate | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [readAloud, setReadAloud] = useState(false);
  const [mode, setMode] = useState<"speak" | "type">("speak");
  const d = useDebate(debate, { readAloud });
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api
      .debate(id)
      .then(setDebate)
      .catch((err: Error) => setLoadError(err.message));
  }, [id]);

  useEffect(() => {
    endRef.current?.scrollIntoView?.({ behavior: "smooth", block: "end" });
  }, [d.entries.length, d.phase, d.verdict]);

  if (loadError) return <Alert>{loadError}</Alert>;
  if (!debate) return <Spinner />;

  const agentSide = debate.user_side === "proposition" ? "opposition" : "proposition";

  return (
    <div className="mx-auto max-w-3xl">
      <Link to="/debate" className="text-sm text-accent">
        ← All debates
      </Link>
      <header className="mt-2 mb-6">
        <p className="eyebrow">Motion</p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight">{debate.motion}</h1>
        <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-muted">
          <span>
            You: <span className="font-medium text-ink capitalize">{debate.user_side}</span>
          </span>
          <span>
            Forge: <span className="font-medium text-ink capitalize">{agentSide}</span>
          </span>
          <span className="capitalize">{debate.difficulty}</span>
          {d.phase !== "finished" && (
            <span className="font-medium text-ink">
              Round {d.round} of {d.rounds}
              {d.roundName && ` · ${d.roundName}`}
            </span>
          )}
          <label className="ml-auto flex items-center gap-2">
            <input type="checkbox" checked={readAloud} onChange={(e) => setReadAloud(e.target.checked)} />
            Read Forge's replies aloud
          </label>
        </div>
      </header>

      <ol className="space-y-4" aria-label="Debate transcript">
        {d.entries.map((e, i) => (
          <Turn key={i} entry={e} />
        ))}
        {d.phase === "agent" && (
          <li className="card border-l-4 border-l-series-2 p-4" aria-live="polite">
            <p className="mb-1 text-xs font-semibold tracking-wide text-muted uppercase">Forge · Round {d.round}</p>
            {d.agentDraft ? (
              <p className="whitespace-pre-wrap text-ink">{d.agentDraft}</p>
            ) : (
              <Spinner label={d.agentTool ? `${TOOL_LABEL[d.agentTool] ?? d.agentTool}…` : "Forge is thinking…"} />
            )}
          </li>
        )}
      </ol>

      <div className="mt-6" ref={endRef}>
        {d.notice && d.phase !== "error" && (
          <div className="mb-4">
            <Alert tone="warn">{d.notice}</Alert>
          </div>
        )}
        {d.phase === "error" && <Alert>{d.error}</Alert>}
        {d.phase === "connecting" && <Spinner label="Joining the debate…" />}
        {d.phase === "judging" && <Spinner label="The judge is deciding…" />}
        {d.phase === "finished" && d.verdict && <VerdictCard verdict={d.verdict} />}
        {(d.phase === "your_turn" || d.phase === "starting_mic" || d.phase === "recording" || d.phase === "processing") && (
          <section className="card p-5" aria-label="Your turn">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-semibold">Your {d.roundName || "speech"}</h2>
              {d.phase === "your_turn" && (
                <div role="tablist" aria-label="Input" className="inline-flex rounded-lg border border-line p-0.5">
                  {(["speak", "type"] as const).map((m) => (
                    <button
                      key={m}
                      role="tab"
                      type="button"
                      aria-selected={mode === m}
                      onClick={() => setMode(m)}
                      className={`rounded-md px-3 py-1 text-sm font-medium ${
                        mode === m ? "bg-accent-soft text-accent-strong" : "text-muted hover:text-ink"
                      }`}
                    >
                      {m === "speak" ? "Speak" : "Type"}
                    </button>
                  ))}
                </div>
              )}
            </div>
            {mode === "type" && d.phase === "your_turn" ? (
              <TextTurn onSubmit={d.submitText} />
            ) : (
              <SpeakTurn d={d} />
            )}
          </section>
        )}
      </div>
    </div>
  );
}

function SpeakTurn({ d }: { d: ReturnType<typeof useDebate> }) {
  if (d.phase === "processing") return <Spinner label="Scoring your speech…" />;
  if (d.phase === "starting_mic") return <Spinner label="Starting the microphone…" />;
  if (d.phase === "your_turn") {
    return (
      <button type="button" className="btn-primary" onClick={d.startSpeaking}>
        <span className="size-2.5 rounded-full bg-current" aria-hidden="true" />
        Start speaking
      </button>
    );
  }
  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3">
        <button type="button" className="btn-primary" onClick={() => void d.finishSpeaking()}>
          <span className="size-2.5 rounded-sm bg-current" aria-hidden="true" />
          Finish my speech
        </button>
        <button type="button" className="btn-ghost" onClick={d.cancelSpeaking}>
          Start over
        </button>
        <span className="ml-auto text-2xl font-semibold tabular-nums">{mmss(d.metrics?.elapsed ?? 0)}</span>
      </div>
      <LevelMeter level={d.level} active />
      <PaceMeter wpm={d.metrics?.est_wpm ?? null} />
      <p className="min-h-10 rounded-lg bg-sunken p-3 text-sm text-muted" aria-live="polite">
        {d.partial || "Your words will appear here as you speak…"}
      </p>
    </div>
  );
}

function TextTurn({ onSubmit }: { onSubmit: (text: string) => void }) {
  const [text, setText] = useState("");
  function submit(e: FormEvent) {
    e.preventDefault();
    if (text.trim()) onSubmit(text.trim());
  }
  return (
    <form onSubmit={submit} className="space-y-3">
      <label htmlFor="turn-text" className="sr-only">
        Your speech
      </label>
      <textarea
        id="turn-text"
        className="input min-h-36 leading-6"
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="State your position, back it with evidence and answer Forge's challenge."
      />
      <button type="submit" className="btn-primary" disabled={!text.trim()}>
        Submit speech
      </button>
    </form>
  );
}

function Turn({ entry }: { entry: DebateEntry }) {
  const isUser = entry.speaker === "user";
  return (
    <li className={`card border-l-4 p-4 ${isUser ? "border-l-series-1" : "border-l-series-2"}`}>
      <p className="mb-1 text-xs font-semibold tracking-wide text-muted uppercase">
        {isUser ? "You" : "Forge"} · Round {entry.round}
      </p>
      <p className="whitespace-pre-wrap text-ink">{entry.text}</p>
      {entry.feedback && <TurnScores feedback={entry.feedback} />}
    </li>
  );
}

function TurnScores({ feedback }: { feedback: Feedback }) {
  const items = [
    ["Overall", feedback.overall],
    ["Pacing", feedback.pacing.score],
    ["Fillers", feedback.fillers.score],
    ["Structure", feedback.structure.score],
  ] as const;
  return (
    <div className="mt-3 flex flex-wrap items-center gap-x-5 gap-y-1 border-t border-line pt-3 text-sm">
      {items.map(([label, value]) => (
        <span key={label}>
          <span className="text-muted">{label} </span>
          <span className="font-semibold text-ink tabular-nums">{Math.round(value)}</span>
        </span>
      ))}
      {feedback.session_id && (
        <Link to={`/sessions/${feedback.session_id}`} className="ml-auto text-accent">
          Full feedback →
        </Link>
      )}
    </div>
  );
}

function VerdictCard({ verdict }: { verdict: Verdict }) {
  const headline =
    verdict.winner === "user" ? "You won the debate" : verdict.winner === "agent" ? "Forge won this one" : "It's a draw";
  return (
    <section className="card p-6" aria-labelledby="verdict-h">
      <p className="eyebrow">Verdict</p>
      <h2 id="verdict-h" className="mt-1 text-2xl font-semibold tracking-tight">
        {headline}
      </h2>
      <dl className="mt-4 flex gap-10">
        <div>
          <dt className="text-sm text-muted">You</dt>
          <dd className="text-4xl font-semibold text-ink">{verdict.user_score}</dd>
        </div>
        <div>
          <dt className="text-sm text-muted">Forge</dt>
          <dd className="text-4xl font-semibold text-ink">{verdict.agent_score}</dd>
        </div>
        {verdict.delivery?.overall != null && (
          <div>
            <dt className="text-sm text-muted">Your delivery</dt>
            <dd className="text-4xl font-semibold text-ink">{Math.round(verdict.delivery.overall)}</dd>
          </div>
        )}
      </dl>
      <p className="mt-4 text-ink">{verdict.summary}</p>
      <div className="mt-5 grid gap-6 md:grid-cols-2">
        <div>
          <h3 className="mb-2 text-sm font-semibold">What worked</h3>
          <ul className="list-disc space-y-1 pl-5 text-sm text-ink">
            {verdict.user_strengths.map((s) => (
              <li key={s}>{s}</li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="mb-2 text-sm font-semibold">To improve</h3>
          <ul className="list-disc space-y-1 pl-5 text-sm text-ink">
            {verdict.user_improvements.map((s) => (
              <li key={s}>{s}</li>
            ))}
          </ul>
        </div>
      </div>
      {verdict.best_user_moment && (
        <blockquote className="mt-5 border-l-2 border-line pl-4 text-sm text-muted italic">
          Best moment: “{verdict.best_user_moment}”
        </blockquote>
      )}
      <div className="mt-6">
        <Link to="/debate" className="btn-primary">
          New debate
        </Link>
      </div>
    </section>
  );
}
