/**
 * Meters: one ratio against its limit (dataviz "meter" / "meter list" forms).
 * The fill is the slot-1 series hue and the track a lighter step of the same ramp.
 * Figures stay in text ink and are always visible, so colour never carries the value alone.
 */

interface MeterProps {
  label: string;
  value: number;
  max?: number;
  figure?: string;
  hint?: string;
  thickness?: number;
}

export function Meter({ label, value, max = 100, figure, hint, thickness = 8 }: MeterProps) {
  const pct = Math.max(0, Math.min(1, value / max)) * 100;
  return (
    <div>
      <div className="mb-1.5 flex items-baseline justify-between gap-3">
        <span className="text-sm font-medium text-ink">{label}</span>
        <span className="text-sm font-semibold text-ink tabular-nums">{figure ?? Math.round(value)}</span>
      </div>
      <div
        role="meter"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={max}
        aria-valuenow={Math.round(value)}
        aria-valuetext={figure}
        className="overflow-hidden rounded-full bg-meter-track"
        style={{ height: thickness }}
      >
        <div className="h-full rounded-full bg-series-1 transition-[width] duration-500" style={{ width: `${pct}%` }} />
      </div>
      {hint && <p className="mt-1 text-xs text-muted">{hint}</p>}
    </div>
  );
}

/** Input level while recording. Not a data chart, just a live affordance. */
export function LevelMeter({ level, active }: { level: number; active: boolean }) {
  return (
    <div
      role="meter"
      aria-label="Microphone level"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(level * 100)}
      className="h-2 w-full overflow-hidden rounded-full bg-meter-track"
    >
      <div
        className={`h-full rounded-full transition-[width] duration-75 ${active ? "bg-series-1" : "bg-faint"}`}
        style={{ width: `${Math.round(level * 100)}%` }}
      />
    </div>
  );
}

interface PaceMeterProps {
  wpm: number | null;
  ideal?: [number, number];
  min?: number;
  max?: number;
}

/**
 * Speaking rate on a fixed 60-220 WPM scale. The ideal band is a labelled
 * reference zone and the current rate is a marker with a surface ring.
 */
export function PaceMeter({ wpm, ideal = [130, 165], min = 60, max = 220 }: PaceMeterProps) {
  const x = (v: number) => ((Math.max(min, Math.min(max, v)) - min) / (max - min)) * 100;
  const verdict = wpm === null ? "Listening…" : wpm < ideal[0] - 10 ? "A little slow" : wpm > ideal[1] + 5 ? "A little fast" : "Good pace";
  return (
    <div>
      <div className="mb-1.5 flex items-baseline justify-between">
        <span className="text-sm font-medium text-ink">Pace</span>
        <span className="text-sm text-ink">
          <span className="font-semibold tabular-nums">{wpm === null ? "–" : Math.round(wpm)}</span>
          <span className="text-muted"> wpm · {verdict}</span>
        </span>
      </div>
      <div
        className="relative h-2 rounded-full bg-sunken"
        role="meter"
        aria-label="Speaking pace in words per minute"
        aria-valuemin={min}
        aria-valuemax={max}
        aria-valuenow={wpm === null ? undefined : Math.round(wpm)}
        aria-valuetext={wpm === null ? "not enough speech yet" : `${Math.round(wpm)} words per minute, ${verdict}`}
      >
        <div
          className="absolute inset-y-0 rounded-full bg-meter-track"
          style={{ left: `${x(ideal[0])}%`, width: `${x(ideal[1]) - x(ideal[0])}%` }}
        />
        {wpm !== null && (
          <div
            className="absolute top-1/2 size-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-series-1 ring-2 ring-surface transition-[left] duration-500"
            style={{ left: `${x(wpm)}%` }}
          />
        )}
      </div>
      <div className="relative mt-1 h-4 text-[11px] text-muted tabular-nums">
        <span className="absolute left-0">{min}</span>
        <span className="absolute -translate-x-1/2" style={{ left: `${(x(ideal[0]) + x(ideal[1])) / 2}%` }}>
          ideal {ideal[0]}–{ideal[1]}
        </span>
        <span className="absolute right-0">{max}</span>
      </div>
    </div>
  );
}

interface RankedBarsProps {
  rows: { label: string; value: number }[];
  unit?: string;
  max?: number;
}

/** Ranked horizontal bars, one hue, value at the tip, square at the baseline, rounded data end. */
export function RankedBars({ rows, unit = "", max }: RankedBarsProps) {
  const top = max ?? Math.max(1, ...rows.map((r) => r.value));
  return (
    <ul className="space-y-2">
      {rows.map((r) => (
        <li key={r.label} className="grid grid-cols-[7rem_1fr] items-center gap-3 text-sm">
          <span className="truncate text-muted" title={r.label}>
            {r.label}
          </span>
          <span className="flex items-center gap-2">
            <span
              className="h-3 rounded-r bg-series-1"
              style={{ width: `${Math.max(2, (r.value / top) * 85)}%` }}
              aria-hidden="true"
            />
            <span className="font-medium text-ink tabular-nums">
              {r.value}
              {unit}
            </span>
          </span>
        </li>
      ))}
    </ul>
  );
}
