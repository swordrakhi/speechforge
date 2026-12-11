import { useLayoutEffect, useMemo, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";

import { spreadLabels } from "./layout";

/**
 * Multi-series score trend (0-100) over sessions.
 *
 * Follows the dataviz method: categorical slots in fixed order (the colour follows
 * the series, never its rank), 2px lines, hairline solid grid, a legend for 2+
 * series plus direct end labels (leader lines when ends collide), and a
 * crosshair that snaps to the nearest session with one tooltip for every series.
 * Arrow keys move the crosshair. The sessions table on the page is the table view.
 */

export interface TrendSeries {
  key: string;
  label: string;
  /** CSS colour, e.g. var(--color-series-1) */
  color: string;
}

export interface TrendPoint {
  id: string;
  label: string; // x tick text, e.g. "Dec 3"
  heading?: string; // tooltip heading, e.g. "Dec 3, 4:05 PM" (defaults to label)
  detail?: string; // tooltip subtitle, e.g. the topic
  values: Record<string, number | null>;
}

const H = 280;
const M = { top: 16, right: 112, bottom: 30, left: 36 };
const TICKS = [0, 25, 50, 75, 100];
const LABEL_GAP = 16;

export function TrendChart({ series, points, title }: { series: TrendSeries[]; points: TrendPoint[]; title: string }) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(720);
  const [hidden, setHidden] = useState<Set<string>>(new Set());
  const [active, setActive] = useState<number | null>(null);

  useLayoutEffect(() => {
    const el = wrapRef.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver(([entry]) => setWidth(Math.max(320, Math.round(entry.contentRect.width))));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const shown = series.filter((s) => !hidden.has(s.key));
  const plotW = width - M.left - M.right;
  const plotH = H - M.top - M.bottom;
  const n = points.length;
  const x = (i: number) => M.left + (n <= 1 ? plotW / 2 : (i / (n - 1)) * plotW);
  const y = (v: number) => M.top + (1 - v / 100) * plotH;

  const paths = useMemo(
    () =>
      shown.map((s) => {
        let d = "";
        let pen = false;
        points.forEach((p, i) => {
          const v = p.values[s.key];
          if (v == null) {
            pen = false;
            return;
          }
          d += `${pen ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`;
          pen = true;
        });
        return { s, d };
      }),
    // x and y are derived from width/points
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [shown, points, width],
  );

  const ends = shown
    .map((s) => {
      for (let i = n - 1; i >= 0; i--) {
        const v = points[i].values[s.key];
        if (v != null) return { s, i, v };
      }
      return null;
    })
    .filter((e): e is { s: TrendSeries; i: number; v: number } => e !== null);
  const labelYs = spreadLabels(
    ends.map((e) => y(e.v)),
    LABEL_GAP,
    M.top + 4,
    M.top + plotH,
  );

  const xTicks = useMemo(() => {
    if (n === 0) return [];
    const count = Math.min(n, Math.max(2, Math.floor(plotW / 90)));
    const idx = new Set<number>();
    for (let k = 0; k < count; k++) idx.add(Math.round((k / Math.max(1, count - 1)) * (n - 1)));
    return [...idx];
  }, [n, plotW]);

  function onPointer(e: PointerEvent<SVGRectElement>) {
    const rect = e.currentTarget.getBoundingClientRect();
    const px = ((e.clientX - rect.left) / rect.width) * plotW;
    setActive(n <= 1 ? 0 : Math.max(0, Math.min(n - 1, Math.round((px / plotW) * (n - 1)))));
  }

  function onKey(e: KeyboardEvent<HTMLDivElement>) {
    if (!n) return;
    if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
      e.preventDefault();
      const step = e.key === "ArrowRight" ? 1 : -1;
      setActive((a) => Math.max(0, Math.min(n - 1, (a ?? (step > 0 ? -1 : n)) + step)));
    } else if (e.key === "Escape") setActive(null);
  }

  const tip = active !== null ? points[active] : null;
  const tipLeft = active !== null ? x(active) : 0;
  const flip = tipLeft > width - 220;

  return (
    <figure className="m-0">
      <figcaption className="sr-only">{title}. The table below lists every value.</figcaption>
      <ul className="mb-3 flex flex-wrap gap-2" aria-label="Series">
        {series.map((s) => {
          const on = !hidden.has(s.key);
          return (
            <li key={s.key}>
              <button
                type="button"
                aria-pressed={on}
                onClick={() =>
                  setHidden((h) => {
                    const next = new Set(h);
                    if (on && shown.length > 1) next.add(s.key);
                    else next.delete(s.key);
                    return next;
                  })
                }
                className={`flex items-center gap-2 rounded-md border px-2 py-1 text-xs ${
                  on ? "border-line text-ink" : "border-transparent text-faint line-through"
                }`}
              >
                <svg width="16" height="4" aria-hidden="true">
                  <line x1="1" y1="2" x2="15" y2="2" stroke={s.color} strokeWidth="2" strokeLinecap="round" opacity={on ? 1 : 0.4} />
                </svg>
                {s.label}
              </button>
            </li>
          );
        })}
      </ul>
      <div
        ref={wrapRef}
        className="relative outline-none"
        tabIndex={0}
        role="group"
        aria-label={`${title}. Use the left and right arrow keys to read each session.`}
        onKeyDown={onKey}
        onBlur={() => setActive(null)}
      >
        <svg width={width} height={H} className="block max-w-full overflow-visible" aria-hidden="true">
          {TICKS.map((t) => (
            <g key={t}>
              <line x1={M.left} x2={M.left + plotW} y1={y(t)} y2={y(t)} stroke={t === 0 ? "var(--color-axis)" : "var(--color-grid)"} strokeWidth="1" />
              <text x={M.left - 8} y={y(t)} dy="0.32em" textAnchor="end" className="fill-muted text-[11px] tabular-nums">
                {t}
              </text>
            </g>
          ))}
          {xTicks.map((i) => (
            <text key={i} x={x(i)} y={H - 8} textAnchor={n > 1 && i === 0 ? "start" : n > 1 && i === n - 1 ? "end" : "middle"} className="fill-muted text-[11px]">
              {points[i].label}
            </text>
          ))}

          {active !== null && <line x1={x(active)} x2={x(active)} y1={M.top} y2={M.top + plotH} stroke="var(--color-axis)" strokeWidth="1" />}

          {paths.map(({ s, d }) => (
            <path key={s.key} d={d} fill="none" stroke={s.color} strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />
          ))}

          {ends.map((e, k) => {
            const ex = x(e.i);
            const ey = y(e.v);
            const ly = labelYs[k];
            const lx = M.left + plotW + 14;
            return (
              <g key={e.s.key}>
                <circle cx={ex} cy={ey} r="4" fill={e.s.color} stroke="var(--color-surface)" strokeWidth="2" />
                {Math.abs(ly - ey) > 2 || ex < M.left + plotW - 1 ? (
                  <polyline points={`${ex + 6},${ey} ${lx - 4},${ly}`} fill="none" stroke="var(--color-axis)" strokeWidth="1" />
                ) : null}
                <text x={lx} y={ly} dy="0.32em" className="fill-ink text-[12px]">
                  <tspan className="font-semibold tabular-nums">{Math.round(e.v)}</tspan>
                  <tspan className="fill-muted"> {e.s.label}</tspan>
                </text>
              </g>
            );
          })}

          {active !== null &&
            shown.map((s) => {
              const v = points[active].values[s.key];
              return v == null ? null : (
                <circle key={s.key} cx={x(active)} cy={y(v)} r="4.5" fill={s.color} stroke="var(--color-surface)" strokeWidth="2" />
              );
            })}

          <rect
            x={M.left}
            y={M.top}
            width={plotW}
            height={plotH}
            fill="transparent"
            onPointerMove={onPointer}
            onPointerLeave={() => setActive(null)}
            style={{ pointerEvents: "all" }}
          />
        </svg>

        {tip && (
          <div
            className="pointer-events-none absolute top-2 z-10 w-52 rounded-lg border border-line bg-surface p-3 text-xs shadow-lg"
            style={flip ? { left: tipLeft - 220 } : { left: tipLeft + 12 }}
            role="status"
          >
            <p className="font-medium text-ink">{tip.heading ?? tip.label}</p>
            {tip.detail && <p className="mb-2 truncate text-muted">{tip.detail}</p>}
            <ul className="space-y-1">
              {shown.map((s) => (
                <li key={s.key} className="flex items-center gap-2">
                  <svg width="12" height="4" aria-hidden="true">
                    <line x1="1" y1="2" x2="11" y2="2" stroke={s.color} strokeWidth="2" strokeLinecap="round" />
                  </svg>
                  <span className="font-semibold text-ink tabular-nums">
                    {tip.values[s.key] == null ? "–" : Math.round(tip.values[s.key]!)}
                  </span>
                  <span className="text-muted">{s.label}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </figure>
  );
}
