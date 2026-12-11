import type { ReactNode } from "react";

import type { Feedback, Tip } from "../api/types";
import { FILLER_KIND_LABEL, mmss, ROLE_LABEL, round, scoreBand, seconds } from "../lib/format";
import { Meter, PaceMeter, RankedBars } from "./charts/Meter";
import { Transcript } from "./Transcript";

const TIP_META: Record<Tip["severity"], { label: string; icon: ReactNode; tone: string }> = {
  warn: {
    label: "Work on this",
    tone: "text-warn",
    icon: <path d="M12 3 2 21h20L12 3Zm0 6v5m0 3v.5" strokeLinecap="round" strokeLinejoin="round" />,
  },
  info: {
    label: "Try this",
    tone: "text-accent",
    icon: <path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Zm0-10v6m0-9v.5" strokeLinecap="round" />,
  },
  praise: {
    label: "Nice work",
    tone: "text-good",
    icon: <path d="m5 12.5 4.5 4.5L19 7.5" strokeLinecap="round" strokeLinejoin="round" />,
  },
};

const VERDICT_TEXT = { too_slow: "a little slow", good: "in the ideal range", too_fast: "a little fast" };

export function FeedbackView({ feedback, clientLatencyMs }: { feedback: Feedback; clientLatencyMs?: number | null }) {
  const fb = feedback;
  const fillerRows = Object.entries(fb.fillers.by_word)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 6)
    .map(([label, value]) => ({ label, value }));
  const serverTotal = fb.latency_ms.total;

  return (
    <div className="space-y-6">
      {/* Headline: one hero figure, then a meter list for the three sub-scores */}
      <section className="card grid gap-6 p-6 md:grid-cols-[minmax(0,14rem)_1fr]" aria-label="Scores">
        <div>
          <p className="eyebrow">Overall</p>
          <p className="mt-1 text-6xl font-semibold tracking-tight text-ink">{Math.round(fb.overall)}</p>
          <p className="mt-1 text-sm text-muted">
            out of 100 · <span className="font-medium text-ink">{scoreBand(fb.overall)}</span>
          </p>
          <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-1 text-sm">
            <dt className="text-muted">Length</dt>
            <dd className="text-ink tabular-nums">{mmss(fb.duration_s)}</dd>
            <dt className="text-muted">Words</dt>
            <dd className="text-ink tabular-nums">{fb.n_words}</dd>
          </dl>
        </div>
        <div className="flex flex-col justify-center gap-5">
          <Meter
            label="Pacing"
            value={fb.pacing.score}
            hint={`${round(fb.pacing.wpm)} words per minute, ${VERDICT_TEXT[fb.pacing.verdict]}`}
          />
          <Meter
            label="Filler words"
            value={fb.fillers.score}
            hint={`${fb.fillers.count} filler${fb.fillers.count === 1 ? "" : "s"}, ${round(fb.fillers.per_minute, 1)} per minute`}
          />
          <Meter
            label="Argument structure"
            value={fb.structure.score}
            hint={
              fb.structure.missing.length
                ? `Missing: ${fb.structure.missing.map((m) => ROLE_LABEL[m as keyof typeof ROLE_LABEL] ?? m).join(", ").toLowerCase()}`
                : "Thesis, support and conclusion all present"
            }
          />
        </div>
      </section>

      {fb.tips.length > 0 && (
        <section className="card p-6" aria-labelledby="tips-h">
          <h2 id="tips-h" className="mb-4 font-semibold">
            Coaching
          </h2>
          <ul className="space-y-3">
            {fb.tips.map((tip, i) => {
              const meta = TIP_META[tip.severity];
              return (
                <li key={i} className="flex gap-3">
                  <svg
                    viewBox="0 0 24 24"
                    className={`mt-0.5 size-5 shrink-0 fill-none stroke-current stroke-2 ${meta.tone}`}
                    aria-hidden="true"
                  >
                    {meta.icon}
                  </svg>
                  <p className="text-sm text-ink">
                    <span className="font-semibold">{meta.label}: </span>
                    {tip.message}
                  </p>
                </li>
              );
            })}
          </ul>
        </section>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <section className="card space-y-4 p-6" aria-labelledby="pace-h">
          <h2 id="pace-h" className="font-semibold">
            Pacing
          </h2>
          <PaceMeter wpm={fb.pacing.wpm} />
          <dl className="grid grid-cols-2 gap-y-1 text-sm">
            <dt className="text-muted">Talking time</dt>
            <dd className="text-right text-ink tabular-nums">{Math.round(fb.pacing.speech_ratio * 100)}%</dd>
            <dt className="text-muted">Rate while talking</dt>
            <dd className="text-right text-ink tabular-nums">{round(fb.pacing.articulation_wpm)} wpm</dd>
            <dt className="text-muted">Pauses over 2 s</dt>
            <dd className="text-right text-ink tabular-nums">{fb.pacing.long_pauses}</dd>
          </dl>
          {fb.pacing.estimated && (
            <p className="text-xs text-muted">Estimated from the text: no audio timing was available.</p>
          )}
        </section>

        <section className="card space-y-4 p-6" aria-labelledby="fill-h">
          <h2 id="fill-h" className="font-semibold">
            Filler words
          </h2>
          {fillerRows.length ? (
            <>
              <RankedBars rows={fillerRows} />
              <ul className="space-y-1 text-sm">
                {Object.entries(fb.fillers.by_kind).map(([kind, n]) => (
                  <li key={kind} className="flex justify-between">
                    <span className="text-muted">{FILLER_KIND_LABEL[kind] ?? kind}</span>
                    <span className="text-ink tabular-nums">{n}</span>
                  </li>
                ))}
              </ul>
            </>
          ) : (
            <p className="text-sm text-muted">No filler words detected. Clean delivery.</p>
          )}
        </section>

        <section className="card space-y-3 p-6" aria-labelledby="struct-h">
          <h2 id="struct-h" className="font-semibold">
            Structure
          </h2>
          <ul className="flex flex-wrap gap-1.5" aria-label="Sentence roles found">
            {Object.entries(fb.structure.roles)
              .filter(([, n]) => n > 0)
              .map(([role, n]) => (
                <li key={role} className="rounded-md bg-sunken px-2 py-0.5 text-xs text-ink">
                  {ROLE_LABEL[role as keyof typeof ROLE_LABEL] ?? role} <span className="text-muted">×{n}</span>
                </li>
              ))}
          </ul>
          {fb.structure.unsupported_claims.length > 0 && (
            <div>
              <p className="mb-1 text-sm font-medium text-ink">Claims without evidence</p>
              <ul className="list-disc space-y-1 pl-5 text-sm text-muted">
                {fb.structure.unsupported_claims.slice(0, 3).map((c) => (
                  <li key={c}>{c}</li>
                ))}
              </ul>
            </div>
          )}
        </section>
      </div>

      <section className="card p-6" aria-labelledby="tr-h">
        <h2 id="tr-h" className="mb-3 font-semibold">
          Transcript
        </h2>
        <Transcript feedback={fb} />
      </section>

      <p className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted">
        {clientLatencyMs != null && <span>Feedback in {seconds(clientLatencyMs)} after you stopped</span>}
        {serverTotal != null && (
          <span>
            Server: {seconds(serverTotal)}
            {fb.latency_ms.transcription != null && ` (transcription ${seconds(fb.latency_ms.transcription)}`}
            {fb.latency_ms.transcription != null && `, scoring ${seconds(fb.latency_ms.scoring ?? 0)})`}
          </span>
        )}
        {serverTotal == null && fb.latency_ms.scoring != null && <span>Scored in {seconds(fb.latency_ms.scoring)}</span>}
        <span>Transcriber: {fb.transcriber}</span>
        <span>Model: {fb.model_version}</span>
      </p>
    </div>
  );
}
