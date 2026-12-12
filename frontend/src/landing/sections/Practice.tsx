import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";

import type { Feedback } from "../../api/types";
import { FeedbackView } from "../../components/FeedbackView";
import { Logo } from "../../components/Logo";
import { FIGURES, SAMPLE } from "../content";

/**
 * Width the app's results view is laid out at before it is scaled into the window.
 * FeedbackView switches layout at the viewport's md and lg breakpoints, so each range
 * gets a width that suits its layout and keeps the app's text readable once scaled.
 */
const contentWidth = () => (window.innerWidth < 768 ? 400 : window.innerWidth < 1024 ? 760 : 1000);

const STEPS = [
  {
    id: "fillers",
    title: "Every um, caught.",
    body: "Fillers get tagged word by word: um, uh, the filler “like”, “you know”, repeats and false starts. The model can tell “it was, like, fine” from “I like this plan”.",
    focus: ['[aria-labelledby="tr-h"]', '[aria-labelledby="fill-h"]'],
  },
  {
    id: "pace",
    title: "Pace from the audio itself.",
    body: "Words per minute, talking time and long pauses come from the timing of the recording, not a guess from the word count.",
    focus: ['[aria-labelledby="pace-h"]', '[aria-label="Scores"]'],
  },
  {
    id: "structure",
    title: "Your argument, sentence by sentence.",
    body: `Every sentence gets a role: thesis, claim, evidence, rebuttal, conclusion. A claim with nothing behind it gets flagged. Read that as a hint, not a ruling: on hand-written speeches the roles are right ${FIGURES.roles.handwritten}% of the time.`,
    focus: ['[aria-labelledby="struct-h"]', '[aria-labelledby="tr-h"]'],
  },
  {
    id: "tips",
    title: "One fix first.",
    body: "Coaching leads with the change that matters most and exactly how to make it, then what worked. Then you run it again.",
    focus: ['[aria-labelledby="tips-h"]', '[aria-label="Scores"]'],
  },
] as const;

type StepId = (typeof STEPS)[number]["id"];

/** The app's real results view, scaled into a window that pans to the region each beat is about. */
function SessionWindow({ step }: { step: StepId | null }) {
  const view = useRef<HTMLDivElement>(null);
  const content = useRef<HTMLDivElement>(null);
  const stepRef = useRef(step);

  // Scale and pan are applied directly to the DOM: they follow layout, not React state.
  const apply = useCallback(() => {
    const v = view.current;
    const c = content.current;
    if (!v || !c) return;
    const current = STEPS.find((s) => s.id === stepRef.current);
    const width = `${contentWidth()}px`;
    if (c.style.width !== width) c.style.width = width;
    const scale = Math.min(1, v.clientWidth / parseFloat(width));
    const regions = [...c.querySelectorAll<HTMLElement>(".fv-region")];
    const focus = new Set(current ? current.focus.flatMap((q) => [...c.querySelectorAll<HTMLElement>(q)]) : []);
    regions.forEach((r) => r.classList.toggle("is-focus", focus.has(r)));
    let shift = 0;
    const target = current ? c.querySelector<HTMLElement>(current.focus[0]) : null;
    if (target) {
      const maxShift = Math.max(0, c.offsetHeight * scale - v.clientHeight);
      shift = Math.min(maxShift, Math.max(0, (target.offsetTop - 12) * scale));
    }
    c.style.transform = `translate3d(0, ${-shift}px, 0) scale(${scale})`;
    if (current) {
      c.dataset.step = current.id;
      c.dataset.focus = "";
    } else {
      delete c.dataset.step;
      delete c.dataset.focus;
    }
  }, []);

  useLayoutEffect(() => {
    const v = view.current;
    const c = content.current;
    if (!v || !c) return;
    c.querySelectorAll("mark").forEach((m, i) => m.style.setProperty("--i", String(i)));
    c.querySelectorAll<HTMLElement>(":scope > div > section, :scope > div > div > section").forEach((r) => r.classList.add("fv-region"));
    apply();
    // Web fonts change the view's height, and with it how far each beat pans.
    void document.fonts?.ready.then(apply);
    if (typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver(apply);
    ro.observe(v);
    ro.observe(c);
    return () => ro.disconnect();
  }, [apply]);

  useEffect(() => {
    stepRef.current = step;
    apply();
  }, [step, apply]);

  return (
    <figure className="m-0 flex h-full flex-col">
      <div className="window flex min-h-0 flex-1 flex-col">
        <div className="flex items-center gap-2.5 border-b border-line bg-surface px-4 py-2.5 font-sans text-[13px] text-muted">
          <Logo size={18} />
          <span className="font-semibold text-ink">SpeechForge</span>
          <span aria-hidden="true">·</span>
          <span className="truncate">Results: {SAMPLE.motion}</span>
        </div>
        <div ref={view} className="window__view min-h-0 flex-1">
          <div ref={content} className="window__content">
            <FeedbackView feedback={SAMPLE.feedback as Feedback} />
          </div>
        </div>
      </div>
      <figcaption className="mt-3 text-[0.875rem] leading-snug font-medium">
        Sample session: a scripted {Math.round(SAMPLE.audio.duration_s)}-second speech, voiced by text-to-speech, timed by the app’s pause detection and scored by its real
        engine. Nothing in this window was typed by hand.
      </figcaption>
    </figure>
  );
}

export function Practice() {
  const [step, setStep] = useState<StepId | null>(null);
  const beats = useRef<HTMLOListElement>(null);

  useEffect(() => {
    const list = beats.current;
    if (!list || typeof IntersectionObserver === "undefined") return;
    list.dataset.js = "";
    const wide = window.matchMedia("(min-width: 1024px)");
    let io: IntersectionObserver | undefined;
    const observe = () => {
      io?.disconnect();
      // Wide: the window sits beside the beats, so the beat crossing mid-screen leads.
      // Narrow: the window covers the top half, so the beat whose heading enters the
      // free area below it leads.
      io = new IntersectionObserver(
        (entries) => {
          for (const e of entries) {
            if (!e.isIntersecting) continue;
            const beat = (e.target as HTMLElement).closest<HTMLElement>("[data-step]");
            if (beat) setStep(beat.dataset.step as StepId);
          }
        },
        { rootMargin: wide.matches ? "-45% 0px -45% 0px" : "-56% 0px 0px 0px" },
      );
      list.querySelectorAll(wide.matches ? "[data-step]" : "[data-step] > h3").forEach((el) => io?.observe(el));
    };
    observe();
    wide.addEventListener("change", observe);
    return () => {
      wide.removeEventListener("change", observe);
      io?.disconnect();
    };
  }, []);

  return (
    <section id="practice" className="bg-stage-100 text-stage-950 [--ring:var(--color-stage-950)]" aria-labelledby="practice-h">
      <div className="mx-auto max-w-[90rem] px-5 pt-28 md:px-10 md:pt-40">
        <h2 id="practice-h" className="display max-w-[13ch] text-[clamp(2.75rem,1.2rem+4.6vw,5.5rem)] text-stage-700">
          Speak once. See what the judge saw.
        </h2>
        <p className="measure mt-6 text-[1.125rem]">
          Talk through a speech, paste one, or upload a recording. When you stop, you get four things back.
        </p>
      </div>

      <div className="mx-auto grid max-w-[90rem] grid-cols-1 px-5 pb-28 md:px-10 md:pb-40 lg:grid-cols-12 lg:gap-x-12 lg:pb-24">
        <div className="window-dock sticky top-0 z-10 -mx-5 mt-10 h-[calc(48svh+1.5rem)] self-start bg-stage-100 px-5 pt-3 pb-3 md:-mx-10 md:px-10 lg:top-[11vh] lg:order-2 lg:col-span-7 lg:mx-0 lg:mt-0 lg:h-[78vh] lg:bg-transparent lg:p-0">
          <SessionWindow step={step} />
        </div>
        <ol ref={beats} className="beats lg:order-1 lg:col-span-5" data-active-step={step ?? undefined}>
          {STEPS.map((s) => (
            <li
              key={s.id}
              id={`practice-${s.id}`}
              data-step={s.id}
              data-active={step === s.id || undefined}
              className="beat flex min-h-[46svh] flex-col justify-center py-10 lg:min-h-[76vh]"
            >
              <h3 className="title text-[clamp(1.75rem,1.2rem+1.6vw,2.5rem)]">{s.title}</h3>
              <p className="measure mt-4 max-w-[42ch] text-[1.0625rem]">{s.body}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
