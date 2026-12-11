import { useMemo, useState } from "react";

import type { Feedback } from "../api/types";
import { annotate } from "../lib/annotate";
import { ROLE_LABEL } from "../lib/format";

const ROLE_STYLE: Record<string, string> = {
  thesis: "border-ink/40 text-ink",
  claim: "border-accent/50 text-accent-strong",
  evidence: "border-good/50 text-good",
  rebuttal: "border-warn/50 text-warn",
  conclusion: "border-ink/40 text-ink",
};

export function Transcript({ feedback }: { feedback: Feedback }) {
  const [showRoles, setShowRoles] = useState(true);
  const [showFillers, setShowFillers] = useState(true);
  const unsupported = useMemo(() => new Set(feedback.structure.unsupported_claims), [feedback]);
  const annotated = useMemo(
    () => annotate(feedback.transcript, feedback.structure.sentences, feedback.fillers.events),
    [feedback],
  );

  if (!feedback.transcript.trim()) {
    return <p className="text-sm text-muted">No words were recognised in this recording.</p>;
  }

  return (
    <div>
      <div className="mb-3 flex flex-wrap gap-4 text-sm" role="group" aria-label="Transcript annotations">
        <label className="flex items-center gap-2 text-muted">
          <input type="checkbox" checked={showRoles} onChange={(e) => setShowRoles(e.target.checked)} />
          Sentence roles
        </label>
        <label className="flex items-center gap-2 text-muted">
          <input type="checkbox" checked={showFillers} onChange={(e) => setShowFillers(e.target.checked)} />
          Highlight fillers
        </label>
      </div>
      <p className="leading-8 text-ink">
        {annotated.length === 0 && feedback.transcript}
        {annotated.map(({ sentence, lead, parts }) => {
          const isUnsupported = sentence.role === "claim" && unsupported.has(sentence.text);
          return (
            <span key={sentence.start}>
              {lead}
              {showRoles && (
                <span
                  className={`mr-1.5 inline-block rounded border px-1.5 align-[1px] text-[11px] leading-4 font-semibold tracking-wide uppercase ${
                    ROLE_STYLE[sentence.role] ?? "border-line text-muted"
                  }`}
                  title={`${ROLE_LABEL[sentence.role] ?? sentence.role} (${Math.round(sentence.confidence * 100)}% confident)`}
                >
                  {ROLE_LABEL[sentence.role] ?? sentence.role}
                  {isUnsupported && <span className="font-normal normal-case"> · needs evidence</span>}
                </span>
              )}
              {parts.map((p, i) =>
                p.filler && showFillers ? (
                  <mark
                    key={i}
                    className="rounded bg-filler-mark px-0.5 text-ink underline decoration-dotted decoration-1 underline-offset-4"
                    title={`Filler: ${p.filler.kind.replace("_", " ")}`}
                  >
                    {p.text}
                    <span className="sr-only"> (filler)</span>
                  </mark>
                ) : (
                  <span key={i}>{p.text}</span>
                ),
              )}
            </span>
          );
        })}
      </p>
    </div>
  );
}
