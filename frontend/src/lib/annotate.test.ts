import { describe, expect, it } from "vitest";

import { FEEDBACK } from "../test/fixtures";
import { annotate } from "./annotate";

describe("annotate", () => {
  it("splits sentences and fillers and rejoins to the exact transcript", () => {
    const out = annotate(FEEDBACK.transcript, FEEDBACK.structure.sentences, FEEDBACK.fillers.events);
    expect(out.map((a) => a.sentence.role)).toEqual(["thesis", "claim", "evidence", "conclusion"]);
    expect(out[0].parts[0]).toMatchObject({ text: "Um", filler: { kind: "filled_pause" } });
    expect(out[0].parts[1].text).toBe(", today I argue we should ban zoos.");
    const joined = out.map((a) => a.lead + a.parts.map((p) => p.text).join("")).join("");
    expect(joined).toBe(FEEDBACK.transcript);
  });

  it("clips overlapping and out-of-range spans", () => {
    const text = "So so we start.";
    const sentences = [{ start: 0, end: 40, text, role: "other" as const, confidence: 1, supported: null }];
    const fillers = [
      { start: 0, end: 2, text: "So", kind: "repetition", confidence: 1 },
      { start: 1, end: 5, text: "o so", kind: "repetition", confidence: 1 },
    ];
    const out = annotate(text, sentences, fillers);
    expect(out[0].parts.map((p) => p.text).join("")).toBe(text);
    expect(out[0].parts.filter((p) => p.filler).map((p) => p.text)).toEqual(["So", " so"]);
  });

  it("keeps trailing text after the last sentence", () => {
    const out = annotate("Hello there. and then", [
      { start: 0, end: 12, text: "Hello there.", role: "other", confidence: 1, supported: null },
    ], []);
    expect(out[0].parts.map((p) => p.text).join("")).toBe("Hello there. and then");
  });
});
