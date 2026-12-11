import { useEffect, useState } from "react";
import { Link } from "react-router";

import { api } from "../api/client";
import type { Health } from "../api/types";
import { useAuth } from "../lib/auth-context";

const MODES = [
  {
    to: "/practice",
    title: "Practice a speech",
    body: "Speak for up to 10 minutes. Pacing, filler-word and argument-structure scores arrive within about two seconds of when you stop.",
    cta: "Start practising",
  },
  {
    to: "/debate",
    title: "Mock debate",
    body: "Argue a motion against an AI opponent that targets your weakest claims, then get a judge's verdict.",
    cta: "Start a debate",
  },
  {
    to: "/history",
    title: "Track progress",
    body: "See how your scores move over time and revisit any past speech with its full feedback.",
    cta: "View history",
  },
];

export function Home() {
  const { user } = useAuth();
  const [health, setHealth] = useState<Health | null>(null);

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth(null));
  }, []);

  return (
    <div className="space-y-10">
      <section>
        <p className="eyebrow">SpeechForge</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight">
          Hi {user?.display_name.split(" ")[0]}, ready to speak?
        </h1>
        <p className="mt-2 max-w-2xl text-muted">
          SpeechForge listens while you talk, then a model trained on 10,000 speeches grades your pacing, filler words
          and argument structure.
        </p>
      </section>

      <section className="grid gap-4 md:grid-cols-3" aria-label="Modes">
        {MODES.map((m) => (
          <Link
            key={m.to}
            to={m.to}
            className="card group flex flex-col gap-2 p-5 transition-colors hover:border-accent"
          >
            <h2 className="font-semibold text-ink">{m.title}</h2>
            <p className="flex-1 text-sm text-muted">{m.body}</p>
            <span className="text-sm font-medium text-accent group-hover:underline">{m.cta} →</span>
          </Link>
        ))}
      </section>

      {health && (
        <section className="card flex flex-wrap gap-x-8 gap-y-2 px-5 py-3 text-sm" aria-label="Service status">
          <Status label="Transcriber" value={health.transcriber} />
          <Status label="Debate agent" value={health.debate_agent === "openai" ? "OpenAI" : "Offline"} />
          <Status label="Model" value={health.model_version} />
          <Status label="Database" value={health.database} />
        </section>
      )}
    </div>
  );
}

function Status({ label, value }: { label: string; value: string }) {
  return (
    <span>
      <span className="text-muted">{label}: </span>
      <span className="font-medium text-ink">{value}</span>
    </span>
  );
}
