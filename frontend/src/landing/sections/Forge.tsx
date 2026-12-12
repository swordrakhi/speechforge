import { useEffect, useState } from "react";

import { SAMPLE } from "../content";
import { useReducedMotion, useSeen } from "../hooks";
import { Icon } from "../parts";

const analysis = SAMPLE.forge.analysis;
const transcript = SAMPLE.feedback.transcript;
const weak = SAMPLE.feedback.structure.unsupported_claims[0] ?? "";
const words = SAMPLE.forge.rebuttal.split(" ");

function StudentSpeech() {
  const at = weak ? transcript.indexOf(weak) : -1;
  if (at < 0) return <p>{transcript}</p>;
  return (
    <p>
      {transcript.slice(0, at)}
      <mark className="rounded-sm bg-stage-800/70 px-0.5 text-white underline decoration-stage-300 decoration-wavy decoration-1 underline-offset-[5px]">
        {weak}
      </mark>{" "}
      <span className="ui rounded-full border border-stage-300 px-2 py-0.5 align-[2px] text-[0.6875rem] whitespace-nowrap text-stage-200">no evidence</span>
      {transcript.slice(at + weak.length)}
    </p>
  );
}

function Rebuttal() {
  const reduced = useReducedMotion();
  const [ref, seen] = useSeen<HTMLParagraphElement>(0.5);
  const [shown, setShown] = useState(0);
  const count = reduced ? words.length : shown;

  useEffect(() => {
    if (!seen || reduced || shown >= words.length) return;
    const id = window.setTimeout(() => setShown((n) => n + 1), 55);
    return () => window.clearTimeout(id);
  }, [seen, reduced, shown]);

  return (
    <p ref={ref} className="title text-[clamp(1.5rem,1.1rem+1.2vw,2.125rem)] text-white">
      <span className="sr-only">{SAMPLE.forge.rebuttal}</span>
      {words.map((w, i) => (
        <span key={i} aria-hidden="true" className="stream-word" data-hidden={i >= count || undefined}>
          {w}{" "}
        </span>
      ))}
    </p>
  );
}

export function Forge() {
  const side = SAMPLE.user_side;
  const forgeSide = side === "proposition" ? "opposition" : "proposition";
  return (
    <section id="forge" className="relative isolate overflow-hidden bg-stage-975 text-stage-200 [--ring:var(--color-stage-200)]" aria-labelledby="forge-h">
      <div className="giant drift absolute top-10 -left-[2vw] -z-10 text-[34vw] text-stage-900" aria-hidden="true">
        Forge
      </div>
      <div className="mx-auto grid max-w-[90rem] grid-cols-1 gap-y-16 px-5 pt-28 pb-28 md:px-10 md:pt-40 md:pb-40 lg:grid-cols-12 lg:gap-x-12">
        <div className="self-start lg:sticky lg:top-[12vh] lg:col-span-5">
          <h2 id="forge-h" className="display max-w-[10ch] text-[clamp(2.75rem,1.2rem+4.6vw,5.5rem)] text-white">
            Then Forge argues back.
          </h2>
          <p className="measure mt-6 text-[1.125rem]">
            Forge is your debate opponent. Before every rebuttal it runs your speech through SpeechForge’s own model, then goes after what you
            actually said. Usually that’s the claim you never backed up.
          </p>
          <ul className="title mt-12 space-y-1 text-[clamp(1.5rem,1.1rem+1.1vw,2rem)] text-white">
            <li>16 motions.</li>
            <li>3 difficulty levels.</li>
            <li>Opening, rebuttal and closing rounds.</li>
            <li>Then a judge’s verdict.</li>
          </ul>
        </div>

        <div className="space-y-10 lg:col-span-7">
          <p className="ui text-[0.75rem] leading-relaxed text-stage-300">
            Motion: {SAMPLE.motion} · You: {side} · Forge: {forgeSide} · {SAMPLE.forge.round} round
          </p>

          <div className="space-y-3">
            <p className="ui text-[0.8125rem] text-stage-300">You</p>
            <div className="text-[1.0625rem] leading-relaxed">
              <StudentSpeech />
            </div>
          </div>

          <div className="rounded-2xl border border-stage-800 bg-stage-950 p-6">
            <p className="flex items-center gap-2.5 text-[0.9375rem] text-stage-200">
              <Icon name="tool" size={18} className="text-stage-300" />
              Forge calls <code className="rounded bg-stage-900 px-1.5 py-0.5 text-[0.875rem] text-white">analyze_user_argument</code>
            </p>
            <ul className="mt-5 space-y-3 text-[0.9375rem]">
              <li className="flex gap-3">
                <Icon name={analysis.thesis ? "check" : "alert"} size={18} className="mt-0.5 text-stage-300" />
                <span>Thesis {analysis.thesis ? "found" : "missing"}</span>
              </li>
              {analysis.claims.map((c) => (
                <li key={c.text} className="flex gap-3">
                  <Icon name={c.supported_by_evidence ? "check" : "alert"} size={18} className="mt-0.5 text-stage-300" />
                  <span>
                    Claim: “{c.text}”{" "}
                    <strong className={c.supported_by_evidence ? "font-semibold text-stage-200" : "font-semibold text-white"}>
                      {c.supported_by_evidence ? "backed by evidence" : "no evidence"}
                    </strong>
                  </span>
                </li>
              ))}
              <li className="flex gap-3 text-stage-300">
                <span className="w-[18px] shrink-0" aria-hidden="true" />
                <span className="tabular-nums">
                  Structure {Math.round(analysis.structure_score)} · {Math.round(analysis.delivery.wpm)} wpm · {analysis.delivery.filler_words} fillers
                </span>
              </li>
            </ul>
          </div>

          <div className="space-y-3">
            <p className="ui text-[0.8125rem] text-stage-300">Forge</p>
            <Rebuttal />
          </div>

          <p className="measure border-t border-stage-800 pt-5 text-[0.875rem] leading-snug text-stage-300">
            Real output from Forge’s offline sparring partner, which runs without an API key, replying to the sample speech above. With an OpenAI key, Forge
            writes every rebuttal live through the Responses API, calling the same analysis tool first.
          </p>
        </div>
      </div>
    </section>
  );
}
