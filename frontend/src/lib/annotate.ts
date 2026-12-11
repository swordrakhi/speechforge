import type { FillerEvent, Sentence } from "../api/types";

export interface Part {
  text: string;
  filler?: FillerEvent;
}

export interface AnnotatedSentence {
  sentence: Sentence;
  /** whitespace between the previous sentence and this one */
  lead: string;
  parts: Part[];
}

/**
 * Split the transcript into sentences, and each sentence into plain text and
 * filler spans, using the character offsets from the model. Overlapping or
 * out-of-range spans are clipped, so the parts always join back to the transcript.
 */
export function annotate(transcript: string, sentences: Sentence[], fillers: FillerEvent[]): AnnotatedSentence[] {
  const sorted = [...fillers].sort((a, b) => a.start - b.start);
  const out: AnnotatedSentence[] = [];
  let cursor = 0;
  for (const s of [...sentences].sort((a, b) => a.start - b.start)) {
    const start = Math.max(s.start, cursor);
    const end = Math.min(Math.max(s.end, start), transcript.length);
    const lead = transcript.slice(cursor, start);
    const parts: Part[] = [];
    let pos = start;
    for (const f of sorted) {
      if (f.end <= pos || f.start >= end) continue;
      const fs = Math.max(f.start, pos);
      const fe = Math.min(f.end, end);
      if (fs > pos) parts.push({ text: transcript.slice(pos, fs) });
      parts.push({ text: transcript.slice(fs, fe), filler: f });
      pos = fe;
    }
    if (pos < end) parts.push({ text: transcript.slice(pos, end) });
    out.push({ sentence: s, lead, parts });
    cursor = end;
  }
  if (cursor < transcript.length && out.length > 0) {
    const last = out[out.length - 1];
    last.parts.push({ text: transcript.slice(cursor) });
  }
  return out;
}
