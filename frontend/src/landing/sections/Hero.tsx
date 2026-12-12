import { useLayoutEffect, useRef, type CSSProperties } from "react";

import { APP, CTA, LINKS } from "../content";
import { useReducedMotion } from "../hooks";
import { Icon, Mark } from "../parts";
import { DEMO_LIMIT_S, SHORT, UNHEARD, useVoiceDemo, type DemoState } from "../voice/useVoiceDemo";
import { IDEAL_WPM } from "../voice/vad";
import { Wave } from "../wave/Wave";

const WORD = "SPEAK";
const SCALE: [number, number] = [60, 220];

export function Nav() {
  return (
    <header className="relative z-10 mx-auto flex w-full max-w-[90rem] items-center justify-between gap-6 px-5 py-5 md:px-10">
      <a href="#top" className="title flex items-center gap-2.5 text-[1.375rem] no-underline">
        <Mark size={30} />
        {/* On the narrowest phones the mark alone, so sign-in and the CTA fit on one line. */}
        <span className="max-[499px]:sr-only">SpeechForge</span>
      </a>
      <nav aria-label="Sections" className="hidden md:block">
        <ul className="ui flex items-center gap-7 text-[0.8125rem] leading-none">
          <li>
            <a className="inline-flex h-6 items-center no-underline hover:underline" href="#practice">
              Practice
            </a>
          </li>
          <li>
            <a className="inline-flex h-6 items-center no-underline hover:underline" href="#forge">
              Forge
            </a>
          </li>
          <li>
            <a className="inline-flex h-6 items-center no-underline hover:underline" href="#engineering">
              Engineering
            </a>
          </li>
          <li>
            <a className="inline-flex h-6 items-center gap-1.5 no-underline hover:underline" href={LINKS.repo}>
              <Icon name="github" size={16} />
              Source
            </a>
          </li>
        </ul>
      </nav>
      <div className="flex shrink-0 items-center gap-4 md:gap-5">
        {APP && (
          <a className="ui inline-flex h-11 items-center text-[0.8125rem] whitespace-nowrap no-underline hover:underline" href={APP.signIn}>
            Sign in
          </a>
        )}
        <a className="btn-ink min-h-11 px-5 text-[0.8125rem] whitespace-nowrap" href={CTA.href}>
          {CTA.label}
        </a>
      </div>
    </header>
  );
}

const mmss = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

function giantNumber(state: DemoState): number | null {
  if (state.phase === "live") return state.wpm;
  if (state.phase === "done" && state.result.kind === "pace") return state.result.wpm;
  return null;
}

/** The pace readout: 60-220 wpm with the ideal band marked. */
function PaceScale({ wpm, label }: { wpm: number | null; label: string }) {
  const x = (v: number) => ((Math.min(SCALE[1], Math.max(SCALE[0], v)) - SCALE[0]) / (SCALE[1] - SCALE[0])) * 100;
  return (
    <div>
      <div className="flex items-baseline justify-between">
        <span className="ui text-[0.8125rem]">Pace</span>
        {wpm === null ? (
          <span className="text-[0.9375rem] font-medium">No reading yet</span>
        ) : (
          <span className="text-[0.9375rem]">
            <span className="figure text-[2rem]">{wpm}</span> <span className="font-semibold">wpm</span>
            <span className="sr-only">, {label}</span>
          </span>
        )}
      </div>
      <div
        className="relative mt-2 h-2.5 rounded-full bg-stage-950/15"
        role="meter"
        aria-label="Speaking pace, words per minute"
        aria-valuemin={SCALE[0]}
        aria-valuemax={SCALE[1]}
        aria-valuenow={wpm ?? undefined}
        aria-valuetext={wpm === null ? "no reading yet" : `${wpm} words per minute`}
      >
        <div
          className="absolute inset-y-0 rounded-full bg-white/75"
          style={{ left: `${x(IDEAL_WPM[0])}%`, width: `${x(IDEAL_WPM[1]) - x(IDEAL_WPM[0])}%` }}
        />
        {wpm !== null && (
          <div
            className="absolute top-1/2 size-4 -translate-x-1/2 -translate-y-1/2 rounded-full bg-stage-950 ring-[3px] ring-white transition-[left] duration-700 ease-[var(--ease-out-expo)]"
            style={{ left: `${x(wpm)}%` }}
          />
        )}
      </div>
      <div className="relative mt-1.5 h-5 text-[0.8125rem] tabular-nums">
        <span className="absolute left-0">{SCALE[0]}</span>
        <span className="absolute -translate-x-1/2 font-semibold" style={{ left: `${(x(IDEAL_WPM[0]) + x(IDEAL_WPM[1])) / 2}%` }}>
          ideal {IDEAL_WPM[0]}–{IDEAL_WPM[1]}
        </span>
        <span className="absolute right-0">{SCALE[1]}</span>
      </div>
    </div>
  );
}

function DemoPanel({ demo }: { demo: ReturnType<typeof useVoiceDemo> }) {
  const { state, start, stop, reset } = demo;
  const wpm = giantNumber(state);

  let action;
  if (state.phase === "live") {
    action = (
      <button type="button" className="btn-white rec-pulse min-h-14 px-7 text-base" onClick={stop}>
        <Icon name="stop" size={18} />
        Stop
      </button>
    );
  } else if (state.phase === "starting") {
    action = (
      <button type="button" className="btn-white min-h-14 px-7 text-base" disabled>
        <Icon name="mic" size={20} />
        Opening mic…
      </button>
    );
  } else if (state.phase === "idle") {
    action = (
      <button type="button" className="btn-white min-h-14 px-7 text-base" onClick={() => void start()}>
        <Icon name="mic" size={20} />
        Try it
      </button>
    );
  } else {
    action = (
      <button type="button" className="btn-white min-h-14 px-7 text-base" onClick={() => (state.phase === "done" ? reset() : void start())}>
        <Icon name="again" size={20} />
        Try again
      </button>
    );
  }

  let status;
  if (state.phase === "idle" || state.phase === "starting") {
    status = <p className="text-[0.9375rem]">Talk for 10 to 60 seconds. It runs in your browser: nothing is recorded or uploaded.</p>;
  } else if (state.phase === "live") {
    status = (
      <p className="text-[0.9375rem]">
        <span className="font-semibold tabular-nums">
          {mmss(state.elapsed)} / {mmss(DEMO_LIMIT_S)}
        </span>
        {" · "}
        {state.quiet ? "Can't hear you yet. Check your mic is on and close." : state.wpm === null ? "Listening. Keep going." : "Estimated from your syllable rate."}
      </p>
    );
  } else if (state.phase === "error") {
    status = (
      <p className="flex gap-2 text-[0.9375rem] font-medium">
        <Icon name="alert" size={20} className="mt-0.5" />
        {state.message}
      </p>
    );
  } else {
    const r = state.result;
    status = (
      <div className="space-y-4">
        <p className="title text-[1.625rem]">{r.kind === "pace" ? r.line : r.kind === "short" ? SHORT : UNHEARD}</p>
        {r.kind === "pace" && (
          <a className="ui inline-flex items-center gap-1.5 text-[0.8125rem] underline" href={CTA.href}>
            {CTA.label === "Run it yourself" ? "Run the full coach yourself" : "Get the full breakdown"}
            <Icon name="arrowOut" size={16} />
          </a>
        )}
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-5">
      <div>{action}</div>
      {status}
      <PaceScale wpm={wpm} label={wpm === null ? "no reading" : `${wpm} words per minute`} />
      <div role="status" aria-live="polite" className="sr-only">
        {demo.announcement}
      </div>
    </div>
  );
}

/**
 * Place the giant word: on wide screens full width, starting just below the headline
 * (white headline type must never sit on the pale letters) and filling the space to
 * the bottom of the hero; on narrow screens across the top of the wave.
 */
function useGiantLayout() {
  const hero = useRef<HTMLElement>(null);
  const h1 = useRef<HTMLHeadingElement>(null);
  const slot = useRef<HTMLDivElement>(null);
  const giant = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const H = hero.current;
    const T = h1.current;
    const S = slot.current;
    const G = giant.current;
    if (!H || !T || !S || !G) return;
    const place = () => {
      const hr = H.getBoundingClientRect();
      const vw = window.innerWidth;
      if (vw >= 1024) {
        const top = T.getBoundingClientRect().bottom - hr.top + 24;
        const size = Math.max(120, Math.min(vw * 0.37, (hr.height - top - 20) / 0.86));
        G.style.top = `${top}px`;
        G.style.fontSize = `${size}px`;
      } else {
        G.style.top = `${S.getBoundingClientRect().top - hr.top}px`;
        G.style.fontSize = `${vw * 0.4}px`;
      }
    };
    place();
    if (typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver(place);
    ro.observe(H);
    ro.observe(T);
    return () => ro.disconnect();
  }, []);
  return { heroRef: hero, h1Ref: h1, slotRef: slot, giantRef: giant };
}

export function Hero() {
  const demo = useVoiceDemo();
  const reduced = useReducedMotion();
  const { state } = demo;
  const number = giantNumber(state);
  const isLive = state.phase === "live";
  const { heroRef, h1Ref, slotRef, giantRef } = useGiantLayout();

  const caption =
    state.phase === "live"
      ? "This is your voice: the newest sound at the front, the last five seconds trailing back. Pauses lie flat."
      : state.phase === "done"
        ? "The shape of your attempt. The flat stretches are your pauses."
        : "The wave is playing a demo pattern until you press Try it.";

  return (
    <section ref={heroRef} id="top" className="hero" data-giant={number === null ? "word" : "number"} aria-labelledby="hero-h">
      <Nav />

      <div ref={giantRef} className="hero__giant giant" aria-hidden="true">
        <span data-layer="word">
          {WORD.split("").map((ch, i) => (
            <span key={i} className="giant-letter" style={{ "--i": i } as CSSProperties}>
              {ch}
            </span>
          ))}
        </span>
        <span data-layer="number">
          {number !== null &&
            String(number)
              .split("")
              .map((d, i) => (
                <span key={`${number}-${i}`} className="digit">
                  {d}
                </span>
              ))}
        </span>
      </div>

      <div className="relative mx-auto grid w-full max-w-[90rem] grid-cols-1 gap-y-6 px-5 md:px-10 lg:grid-cols-12 lg:gap-x-8">
        <div className="relative z-10 pt-4 lg:col-span-5 lg:pt-8 xl:col-span-4">
          <h1 ref={h1Ref} id="hero-h" className="display text-[clamp(3rem,1.6rem+4.6vw,5.75rem)] text-white">
            Hear what the judge hears.
          </h1>
          <p className="measure mt-5 max-w-[34ch] text-[1.125rem] leading-snug font-medium">
            SpeechForge times your pace, catches every filler and maps your argument. Then Forge, your AI opponent, argues back.
          </p>
        </div>

        <div ref={slotRef} className="relative -mx-5 h-[46svh] min-h-72 md:-mx-10 lg:pointer-events-none lg:absolute lg:inset-x-[24%] lg:top-[12%] lg:mx-0 lg:h-[76%] lg:min-h-0">
          <Wave isLive={isLive} frozen={state.phase === "done"} live={demo.live} read={demo.read} reducedMotion={reduced} />
        </div>

        <div className="relative z-10 max-w-sm pb-4 lg:col-span-3 lg:col-start-10 lg:self-center lg:pb-0">
          <DemoPanel demo={demo} />
        </div>
      </div>

      <div className="relative mx-auto flex w-full max-w-[90rem] items-end justify-between gap-6 px-5 pt-6 pb-6 md:px-10">
        <p className="max-w-[38ch] text-[0.875rem] leading-snug font-medium">{caption}</p>
        <a href="#practice" className="ui hidden shrink-0 items-center gap-2 text-[0.8125rem] no-underline hover:underline sm:inline-flex">
          How it coaches
          <Icon name="arrowDown" size={18} />
        </a>
      </div>
    </section>
  );
}
