import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router";

import { api } from "../api/client";
import type { SessionSummary } from "../api/types";
import { TrendChart, type TrendPoint, type TrendSeries } from "../components/charts/TrendChart";
import { Alert, EmptyState, PageHeader, Spinner } from "../components/ui";
import { dateTime, mmss, round, shortDate, timeOnly } from "../lib/format";
import { mean, recentTrend } from "../lib/stats";

// Fixed categorical order: a series keeps its colour whatever the filters show.
const SERIES: TrendSeries[] = [
  { key: "overall", label: "Overall", color: "var(--color-series-1)" },
  { key: "pacing", label: "Pacing", color: "var(--color-series-2)" },
  { key: "fillers", label: "Fillers", color: "var(--color-series-3)" },
  { key: "structure", label: "Structure", color: "var(--color-series-4)" },
];

const RANGES = [
  { value: 7, label: "Last 7 days" },
  { value: 30, label: "Last 30 days" },
  { value: 90, label: "Last 90 days" },
  { value: 0, label: "All time" },
];

type ModeFilter = "all" | "practice" | "debate";

export function History() {
  const [sessions, setSessions] = useState<SessionSummary[] | null>(null);
  const [loadedAt, setLoadedAt] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [range, setRange] = useState(30);
  const [mode, setMode] = useState<ModeFilter>("all");

  useEffect(() => {
    api
      .sessions({ limit: 200 })
      .then((s) => {
        setLoadedAt(Date.now());
        setSessions(s);
      })
      .catch((err: Error) => setError(err.message));
  }, []);

  const filtered = useMemo(() => {
    if (!sessions) return [];
    const since = range ? loadedAt - range * 86_400_000 : 0;
    return sessions
      .filter((s) => (mode === "all" || s.mode === mode) && new Date(s.created_at).getTime() >= since)
      .sort((a, b) => a.created_at.localeCompare(b.created_at));
  }, [sessions, range, mode, loadedAt]);

  // Ticks show the date, or the time of day when every session is from the same day.
  const sameDay = new Set(filtered.map((s) => new Date(s.created_at).toDateString())).size === 1;
  const points: TrendPoint[] = filtered.map((s) => ({
    id: s.id,
    label: sameDay ? timeOnly(s.created_at) : shortDate(s.created_at),
    heading: dateTime(s.created_at),
    detail: s.topic ?? (s.mode === "debate" ? "Debate turn" : "Practice"),
    values: { overall: s.overall, pacing: s.pacing_score, fillers: s.filler_score, structure: s.structure_score },
  }));

  if (error) return <Alert>{error}</Alert>;
  if (!sessions) return <Spinner />;

  if (sessions.length === 0) {
    return (
      <div>
        <PageHeader title="History" />
        <EmptyState title="No sessions yet">
          Your scores will appear here after your first speech.{" "}
          <Link to="/practice" className="font-medium text-accent">
            Start practising
          </Link>
        </EmptyState>
      </div>
    );
  }

  const { recent, delta } = recentTrend(filtered);
  const best = Math.max(...filtered.map((s) => s.overall ?? 0));
  const seconds = filtered.reduce((a, s) => a + s.duration_s, 0);
  const fillerAvg = mean(filtered.map((s) => s.filler_count).filter((v): v is number => v != null));

  return (
    <div>
      <PageHeader title="History" subtitle="How your speaking scores are moving." />

      <div className="mb-6 flex flex-wrap items-end gap-3" role="group" aria-label="Filters">
        <div>
          <label htmlFor="range" className="label">
            Date range
          </label>
          <select id="range" className="input" value={range} onChange={(e) => setRange(Number(e.target.value))}>
            {RANGES.map((r) => (
              <option key={r.value} value={r.value}>
                {r.label}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="mode" className="label">
            Type
          </label>
          <select id="mode" className="input" value={mode} onChange={(e) => setMode(e.target.value as ModeFilter)}>
            <option value="all">All sessions</option>
            <option value="practice">Practice</option>
            <option value="debate">Debate turns</option>
          </select>
        </div>
      </div>

      {filtered.length === 0 ? (
        <EmptyState title="No sessions match these filters">Try a longer date range.</EmptyState>
      ) : (
        <>
          <section className="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-4" aria-label="Summary">
            <StatTile label="Sessions" value={String(filtered.length)} />
            <StatTile
              label="Average score, last 5"
              value={round(recent)}
              delta={delta}
              deltaLabel="vs the 5 before"
            />
            <StatTile label="Best score" value={round(best)} />
            <StatTile
              label="Speaking time"
              value={seconds >= 3600 ? `${(seconds / 3600).toFixed(1)} h` : mmss(seconds)}
              note={fillerAvg != null ? `${round(fillerAvg, 1)} fillers per session` : undefined}
            />
          </section>

          <section className="card mb-6 p-5" aria-labelledby="trend-h">
            <h2 id="trend-h" className="mb-1 font-semibold">
              Scores over time
            </h2>
            <p className="mb-4 text-sm text-muted">Each point is one session, scored out of 100.</p>
            {points.length >= 2 ? (
              <TrendChart title="Scores over time" series={SERIES} points={points} />
            ) : (
              <p className="text-sm text-muted">Complete one more session in this range to see a trend.</p>
            )}
          </section>

          <section className="card overflow-x-auto" aria-labelledby="table-h">
            <h2 id="table-h" className="px-5 pt-5 pb-3 font-semibold">
              Sessions
            </h2>
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-line text-left text-xs text-muted">
                  <th scope="col" className="px-5 py-2 font-medium">
                    Date
                  </th>
                  <th scope="col" className="px-3 py-2 font-medium">
                    Topic
                  </th>
                  <th scope="col" className="px-3 py-2 text-right font-medium">
                    Length
                  </th>
                  {SERIES.map((s) => (
                    <th key={s.key} scope="col" className="px-3 py-2 text-right font-medium">
                      {s.label}
                    </th>
                  ))}
                  <th scope="col" className="px-5 py-2 text-right font-medium">
                    WPM
                  </th>
                </tr>
              </thead>
              <tbody className="tabular-nums">
                {[...filtered].reverse().map((s) => (
                  <tr key={s.id} className="border-b border-line last:border-0 hover:bg-sunken">
                    <td className="px-5 py-2 whitespace-nowrap text-muted">{dateTime(s.created_at)}</td>
                    <td className="max-w-64 px-3 py-2">
                      <Link to={`/sessions/${s.id}`} className="block truncate font-medium text-ink hover:text-accent">
                        {s.topic || "Untitled"}
                      </Link>
                      <span className="text-xs text-muted">
                        {s.mode === "debate" ? "Debate" : "Practice"} · {s.input_mode}
                      </span>
                    </td>
                    <td className="px-3 py-2 text-right text-muted">{mmss(s.duration_s)}</td>
                    <td className="px-3 py-2 text-right font-semibold text-ink">{round(s.overall)}</td>
                    <td className="px-3 py-2 text-right">{round(s.pacing_score)}</td>
                    <td className="px-3 py-2 text-right">{round(s.filler_score)}</td>
                    <td className="px-3 py-2 text-right">{round(s.structure_score)}</td>
                    <td className="px-5 py-2 text-right text-muted">{round(s.wpm)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        </>
      )}
    </div>
  );
}

function StatTile({
  label,
  value,
  delta,
  deltaLabel,
  note,
}: {
  label: string;
  value: string;
  delta?: number | null;
  deltaLabel?: string;
  note?: string;
}) {
  const up = delta != null && delta > 0.05;
  const down = delta != null && delta < -0.05;
  return (
    <div className="card p-4">
      <p className="text-sm text-muted">{label}</p>
      <p className="mt-1 text-3xl font-semibold tracking-tight text-ink">{value}</p>
      {delta != null && (
        <p className={`mt-1 text-xs ${up ? "text-good" : down ? "text-bad" : "text-muted"}`}>
          <span aria-hidden="true">{up ? "▲ " : down ? "▼ " : ""}</span>
          {up ? "+" : ""}
          {round(delta, 1)} {deltaLabel}
        </p>
      )}
      {note && <p className="mt-1 text-xs text-muted">{note}</p>}
    </div>
  );
}
