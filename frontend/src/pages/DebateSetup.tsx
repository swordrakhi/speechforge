import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router";

import { api } from "../api/client";
import type { Debate, Difficulty, Side } from "../api/types";
import { Alert, PageHeader } from "../components/ui";
import { dateTime } from "../lib/format";

const DIFFICULTY: { value: Difficulty; label: string; body: string }[] = [
  { value: "easy", label: "Easy", body: "Encouraging, leaves openings" },
  { value: "medium", label: "Medium", body: "Firm and fair" },
  { value: "hard", label: "Hard", body: "Relentless, pre-empts you" },
];

export function DebateSetup() {
  const navigate = useNavigate();
  const [motions, setMotions] = useState<string[]>([]);
  const [motion, setMotion] = useState("");
  const [custom, setCustom] = useState("");
  const [side, setSide] = useState<Side>("proposition");
  const [difficulty, setDifficulty] = useState<Difficulty>("medium");
  const [rounds, setRounds] = useState(3);
  const [past, setPast] = useState<Debate[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api
      .motions()
      .then((m) => {
        setMotions(m);
        setMotion((cur) => cur || m[0] || "");
      })
      .catch(() => undefined);
    api
      .debates()
      .then(setPast)
      .catch(() => setPast([]));
  }, []);

  const chosen = motion === "__custom" ? custom.trim() : motion;

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const d = await api.createDebate({ motion: chosen, user_side: side, difficulty, rounds });
      navigate(`/debate/${d.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't start the debate");
      setBusy(false);
    }
  }

  return (
    <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_20rem]">
      <div>
        <PageHeader
          title="Mock debate"
          subtitle="Argue a motion against Forge, an AI opponent that goes after your weakest claims. A judge scores the clash at the end."
        />
        <form onSubmit={submit} className="card space-y-6 p-6">
          <div>
            <label htmlFor="motion" className="label">
              Motion
            </label>
            <select id="motion" className="input" value={motion} onChange={(e) => setMotion(e.target.value)}>
              {motions.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
              <option value="__custom">Write my own…</option>
            </select>
            {motion === "__custom" && (
              <input
                className="input mt-2"
                aria-label="Custom motion"
                placeholder="We should…"
                minLength={5}
                maxLength={500}
                required
                value={custom}
                onChange={(e) => setCustom(e.target.value)}
              />
            )}
          </div>

          <fieldset>
            <legend className="label">Your side</legend>
            <div className="grid grid-cols-2 gap-2">
              {(["proposition", "opposition"] as const).map((s) => (
                <label
                  key={s}
                  className={`cursor-pointer rounded-lg border p-3 text-sm ${
                    side === s ? "border-accent bg-accent-soft" : "border-line hover:bg-sunken"
                  }`}
                >
                  <input
                    type="radio"
                    name="side"
                    value={s}
                    checked={side === s}
                    onChange={() => setSide(s)}
                    className="sr-only"
                  />
                  <span className="block font-medium capitalize text-ink">{s}</span>
                  <span className="text-muted">{s === "proposition" ? "You argue for the motion" : "You argue against it"}</span>
                </label>
              ))}
            </div>
          </fieldset>

          <fieldset>
            <legend className="label">Difficulty</legend>
            <div className="grid grid-cols-3 gap-2">
              {DIFFICULTY.map((d) => (
                <label
                  key={d.value}
                  className={`cursor-pointer rounded-lg border p-3 text-sm ${
                    difficulty === d.value ? "border-accent bg-accent-soft" : "border-line hover:bg-sunken"
                  }`}
                >
                  <input
                    type="radio"
                    name="difficulty"
                    value={d.value}
                    checked={difficulty === d.value}
                    onChange={() => setDifficulty(d.value)}
                    className="sr-only"
                  />
                  <span className="block font-medium text-ink">{d.label}</span>
                  <span className="text-muted">{d.body}</span>
                </label>
              ))}
            </div>
          </fieldset>

          <div className="max-w-40">
            <label htmlFor="rounds" className="label">
              Rounds
            </label>
            <select id="rounds" className="input" value={rounds} onChange={(e) => setRounds(Number(e.target.value))}>
              <option value={1}>1 (closing only)</option>
              <option value={2}>2</option>
              <option value={3}>3 (opening, rebuttal, closing)</option>
            </select>
          </div>

          {error && <Alert>{error}</Alert>}
          <button type="submit" className="btn-primary" disabled={busy || chosen.length < 5}>
            {busy ? "Setting up…" : "Start debate"}
          </button>
        </form>
      </div>

      <aside aria-labelledby="past-h">
        <h2 id="past-h" className="mb-3 font-semibold">
          Past debates
        </h2>
        {past === null ? null : past.length === 0 ? (
          <p className="text-sm text-muted">Your debates will show up here.</p>
        ) : (
          <ul className="space-y-2">
            {past.map((d) => (
              <li key={d.id}>
                <Link to={`/debate/${d.id}`} className="card block p-3 hover:border-accent">
                  <p className="line-clamp-2 text-sm font-medium text-ink">{d.motion}</p>
                  <p className="mt-1 text-xs text-muted">
                    {dateTime(d.created_at)} · {d.difficulty} ·{" "}
                    {d.status === "finished" && d.verdict
                      ? d.verdict.winner === "user"
                        ? `You won ${d.verdict.user_score}–${d.verdict.agent_score}`
                        : d.verdict.winner === "agent"
                          ? `Forge won ${d.verdict.agent_score}–${d.verdict.user_score}`
                          : "Draw"
                      : "In progress"}
                  </p>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </aside>
    </div>
  );
}
