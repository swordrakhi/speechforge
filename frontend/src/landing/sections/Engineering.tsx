import type { CSSProperties, ReactNode } from "react";

import { AUTHOR, FIGURES, LINKS } from "../content";
import { useSeen } from "../hooks";
import { Icon } from "../parts";

const fmt = (n: number) => n.toLocaleString("en-US");
const F = FIGURES;

function Row({ figure, unit, chart, children }: { figure: string; unit: string; chart: ReactNode; children: ReactNode }) {
  const [ref, seen] = useSeen<HTMLDivElement>(0.3);
  return (
    <div ref={ref} data-seen={seen} className="grid grid-cols-1 gap-x-12 gap-y-8 border-t border-stage-200 py-14 md:py-20 lg:grid-cols-12">
      <h3 className="lg:col-span-4">
        <span className="figure block text-[clamp(4rem,2.6rem+4.4vw,6rem)] text-stage-600">{figure}</span>
        <span className="title mt-3 block text-[1.375rem]">{unit}</span>
      </h3>
      <div className="lg:col-span-5 lg:pt-3">{chart}</div>
      <div className="measure text-[1rem] leading-relaxed lg:col-span-3 lg:pt-3">{children}</div>
    </div>
  );
}

function CorpusChart() {
  const parts = [
    { label: "Train", n: F.corpus.train, topics: F.corpus.topics.train, tone: "bg-stage-600" },
    { label: "Validation", n: F.corpus.val, topics: F.corpus.topics.val, tone: "bg-stage-300" },
    { label: "Test", n: F.corpus.test, topics: F.corpus.topics.test, tone: "bg-stage-900" },
  ];
  return (
    <figure className="m-0">
      <div className="grow-x flex h-10 gap-0.5 overflow-hidden rounded-md" aria-hidden="true">
        {parts.map((p) => (
          <div key={p.label} className={p.tone} style={{ flexGrow: p.n }} />
        ))}
      </div>
      <figcaption className="mt-4 grid grid-cols-3 gap-4 text-[0.875rem]">
        {parts.map((p) => (
          <span key={p.label} className="flex gap-2">
            <span className={`mt-1.5 size-2.5 shrink-0 rounded-sm ${p.tone}`} aria-hidden="true" />
            <span>
              <span className="font-semibold tabular-nums">{fmt(p.n)}</span> {p.label.toLowerCase()}
              <br />
              <span className="tabular-nums">{p.topics} topics</span>
            </span>
          </span>
        ))}
      </figcaption>
    </figure>
  );
}

function ModelChart() {
  const heads = [
    ["Word Transformer, 4 layers", "a filler tag for every word"],
    ["Sentence Transformer, 2 layers", "a role for every sentence"],
    ["Attention pooling + audio timing", "pacing and structure scores"],
  ];
  return (
    <ol className="space-y-2.5 text-[0.9375rem]" aria-label="SpeechForgeNet heads">
      {heads.map(([block, out]) => (
        <li key={block} className="grid grid-cols-1 items-center gap-x-3 gap-y-1 sm:grid-cols-[17rem_auto_1fr]">
          <span className="rounded-lg bg-stage-950 px-3.5 py-2.5 font-semibold whitespace-nowrap text-white">{block}</span>
          <svg width="28" height="12" viewBox="0 0 28 12" aria-hidden="true" className="hidden text-stage-600 sm:block">
            <path d="M0 6h24m0 0-5-5m5 5-5 5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <span>{out}</span>
        </li>
      ))}
    </ol>
  );
}

function FillerChart() {
  const rows = [
    { label: "SpeechForgeNet", v: F.filler.model, tone: "bg-stage-600" },
    { label: "A filler-word list", v: F.filler.wordList, tone: "bg-stage-300" },
  ];
  return (
    <figure className="m-0 space-y-4">
      {rows.map((r) => (
        <div key={r.label}>
          <div className="mb-1.5 flex justify-between text-[0.9375rem]">
            <span className="font-medium">{r.label}</span>
            <span className="font-semibold tabular-nums">{r.v.toFixed(2)}</span>
          </div>
          <div className="h-3 rounded-full bg-stage-100" aria-hidden="true">
            <div className={`grow-x h-full rounded-full ${r.tone}`} style={{ width: `${r.v * 100}%` }} />
          </div>
        </div>
      ))}
      <figcaption className="text-[0.875rem]">Token-level F1, 0 to 1, on {fmt(F.corpus.test)} test speeches.</figcaption>
    </figure>
  );
}

function LatencyChart() {
  const s = F.stopToFeedback;
  const ticks = [0, 500, 1000, 1500, 2000];
  return (
    <figure className="m-0">
      <div className="relative h-14 overflow-hidden rounded-md border border-stage-200 bg-[repeating-linear-gradient(135deg,var(--color-stage-100)_0_6px,transparent_6px_12px)]">
        <div className="grow-x absolute inset-y-0 left-0 bg-stage-600" style={{ width: `max(4px, ${(s.max / s.budget) * 100}%)` }} />
        <p className="absolute inset-y-0 left-5 flex items-center text-[0.875rem] font-medium">Transcription’s share. Not measured yet with Wispr Flow or OpenAI.</p>
      </div>
      <div className="relative mt-1.5 h-5 text-[0.8125rem] tabular-nums" aria-hidden="true">
        {ticks.map((t) => (
          <span key={t} className="absolute -translate-x-1/2 whitespace-nowrap first:translate-x-0 last:-translate-x-full" style={{ left: `${(t / s.budget) * 100}%` }}>
            {t === 0 ? "0" : `${fmt(t)} ms`}
          </span>
        ))}
      </div>
      <figcaption className="mt-3 text-[0.875rem]">
        The blue sliver at the left is the slowest of those runs, {s.max} ms, on the 2-second budget from stop to feedback.
      </figcaption>
    </figure>
  );
}

function RolesChart() {
  const r = F.roles;
  return (
    <figure className="m-0">
      <div className="grid w-fit grid-cols-[repeat(12,1rem)] gap-1.5 sm:grid-cols-[repeat(15,1rem)]" role="img" aria-label={`${r.correct} of ${r.sentences} sentence roles right`}>
        {Array.from({ length: r.sentences }, (_, i) => (
          <span
            key={i}
            className={`dot size-4 rounded-full ${i < r.correct ? "bg-stage-600" : "border-2 border-stage-300 bg-transparent"}`}
            style={{ "--i": i } as CSSProperties}
          />
        ))}
      </div>
      <figcaption className="mt-4 flex flex-wrap gap-x-5 gap-y-1 text-[0.875rem]">
        <span className="flex items-center gap-2">
          <span className="size-3 rounded-full bg-stage-600" aria-hidden="true" /> {r.correct} right
        </span>
        <span className="flex items-center gap-2">
          <span className="size-3 rounded-full border-2 border-stage-300" aria-hidden="true" /> {r.sentences - r.correct} wrong
        </span>
        <span>
          {r.sentences} sentences from {r.speeches} hand-written speeches
        </span>
      </figcaption>
    </figure>
  );
}

const PIPELINE: [string, string][] = [
  ["Browser mic", "16 kHz audio"],
  ["WebSocket", "1-second chunks"],
  ["Transcriber", "Wispr Flow, OpenAI or mock"],
  ["Pause detection", "20 ms frames"],
  ["SpeechForgeNet", "PyTorch, on CPU"],
  ["Feedback", "scores, tips, transcript"],
];

function Pipeline() {
  return (
    <div className="border-t border-stage-200 py-14 md:py-20">
      <h3 className="title text-[clamp(1.75rem,1.2rem+1.6vw,2.5rem)]">How a speech moves through it</h3>
      <ol className="mt-8 flex flex-col gap-2 lg:flex-row lg:items-stretch lg:gap-0">
        {PIPELINE.map(([name, note], i) => (
          <li key={name} className="flex flex-col items-start lg:flex-1 lg:flex-row lg:items-stretch">
            <div className="w-full rounded-xl bg-white px-4 py-3.5 shadow-[0_1px_0_rgb(0_25_38/0.06),0_0_0_1px_rgb(0_25_38/0.1)]">
              <p className="font-semibold">{name}</p>
              <p className="text-[0.875rem]">{note}</p>
            </div>
            {i < PIPELINE.length - 1 && (
              <svg className="my-1 ml-5 shrink-0 rotate-90 self-start text-stage-600 lg:mx-1.5 lg:my-0 lg:rotate-0 lg:self-center" width="20" height="12" viewBox="0 0 20 12" aria-hidden="true">
                <path d="M0 6h16m0 0-5-5m5 5-5 5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            )}
          </li>
        ))}
      </ol>
      <div className="mt-10 grid grid-cols-1 gap-8 text-[1rem] leading-relaxed lg:grid-cols-3">
        <p className="measure">
          <strong className="font-semibold">Forge</strong> runs on OpenAI’s Responses API with two tools. Before each rebuttal it calls{" "}
          <code className="rounded bg-stage-100 px-1 text-[0.9375rem]">analyze_user_argument</code>, which sends the student’s turn through SpeechForgeNet.
        </p>
        <p className="measure">
          <strong className="font-semibold">The stack:</strong> React and TypeScript, FastAPI, PostgreSQL, Docker. The AWS setup (ECS Fargate, RDS, CloudFront) is written in
          Terraform and validated in CI. It isn’t deployed yet.
        </p>
        <p className="measure">
          <strong className="font-semibold">CI</strong> runs five jobs on every push: the ML tests, the backend against PostgreSQL, the frontend, the Docker images and
          Terraform.
        </p>
      </div>
    </div>
  );
}

export function Engineering() {
  return (
    <section id="engineering" className="bg-stage-50 text-stage-950 [--ring:var(--color-stage-700)]" aria-labelledby="eng-h">
      <div className="mx-auto max-w-[90rem] px-5 pt-28 pb-20 md:px-10 md:pt-40">
        <h2 id="eng-h" className="display max-w-[12ch] text-[clamp(2.75rem,1.2rem+4.6vw,5.5rem)] text-stage-600">
          Built to be checked.
        </h2>
        <p className="measure mt-6 text-[1.125rem]">
          Every number here comes from the repository’s own evaluation and benchmark files, the unflattering ones too.
        </p>

        <div className="mt-14">
          <Row figure={fmt(F.corpus.total)} unit="generated speeches" chart={<CorpusChart />}>
            Built on real arguments from IBM’s ArgQ-30k dataset (CC BY 3.0). Code adds the fillers, pauses and pacing. Test topics never appear in training.
          </Row>
          <Row figure={`${(F.parameters / 1e6).toFixed(1)}M`} unit="parameters" chart={<ModelChart />}>
            One multi-task PyTorch model, small enough to train and run on a laptop CPU. A typical speech scores in {F.cpuP50} ms.
          </Row>
          <Row figure={F.filler.model.toFixed(2)} unit="filler F1" chart={<FillerChart />}>
            Against {F.filler.wordList.toFixed(2)} for a plain list of filler words. On ambiguous words like “like” and “so”, it’s right {F.filler.ambiguous}% of the time.
          </Row>
          <Row figure={`${F.stopToFeedback.max} ms`} unit="from stop to feedback with a mock transcriber, worst case" chart={<LatencyChart />}>
            {F.stopToFeedback.p50} ms typically, over {F.stopToFeedback.sessions} sessions on a laptop CPU with the mock transcriber. A real transcriber adds its own round
            trip on top. The goal for the whole trip is under 2 seconds.
          </Row>
          <Row figure={`${F.roles.handwritten}%`} unit="of sentence roles right on hand-written speeches" chart={<RolesChart />}>
            On generated speeches it scores {F.roles.generatedF1.toFixed(3)} macro-F1. Real speech is harder, so the app shows structure feedback as a hint, never a verdict.
          </Row>
          <Pipeline />
        </div>

        <div className="flex flex-col gap-10 border-t border-stage-200 pt-14 md:flex-row md:items-end md:justify-between">
          <div className="flex flex-wrap gap-3">
            <a className="btn-ink" href={LINKS.repo}>
              <Icon name="github" size={18} />
              Source code
            </a>
            <a className="btn-line" href={LINKS.modelCard}>
              Model card
              <Icon name="arrowOut" size={18} />
            </a>
            <a className="btn-line" href={LINKS.architecture}>
              Architecture
              <Icon name="arrowOut" size={18} />
            </a>
          </div>
          <p className="title text-[clamp(1.5rem,1.1rem+1.2vw,2.25rem)]">Built by {AUTHOR}.</p>
        </div>
      </div>
    </section>
  );
}
