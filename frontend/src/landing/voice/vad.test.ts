import { describe, expect, it } from "vitest";

import { EnergyVAD, mergeSegments, paceVerdict, VAD_RATE } from "./vad";

/**
 * Deterministic speech-like signal: phrases of 10 voiced syllables (140 ms Hann-windowed
 * 160 Hz tone with two harmonics, 0.24 s apart) separated by 0.8 s pauses, over a faint
 * hum. The same formula in Python, fed to backend/app/audio/vad.py in 1 s chunks,
 * produced the expected values below.
 */
function signal(seconds = 14): Int16Array {
  const n = Math.floor(seconds * VAD_RATE);
  const x = new Float64Array(n);
  for (let i = 0; i < n; i++) x[i] = 0.002 * Math.sin(i * 0.731) * Math.sin(i * 1.917);
  for (let start = 0.5; start < seconds - 2.6; start += 10 * 0.24 + 0.8) {
    for (let k = 0; k < 10; k++) {
      const s0 = start + k * 0.24;
      const amp = 0.25 + 0.1 * ((k * 7) % 3);
      for (let i = Math.ceil(s0 * VAD_RATE); i / VAD_RATE < s0 + 0.14; i++) {
        const t = i / VAD_RATE;
        const env = 0.5 - 0.5 * Math.cos((2 * Math.PI * (t - s0)) / 0.14);
        x[i] += amp * env * (Math.sin(2 * Math.PI * 160 * t) + 0.5 * Math.sin(2 * Math.PI * 320 * t) + 0.25 * Math.sin(2 * Math.PI * 480 * t));
      }
    }
  }
  return Int16Array.from(x, (v) => Math.round(Math.max(-1, Math.min(1, v)) * 32767));
}

const toFloat = (pcm: Int16Array) => Float32Array.from(pcm, (v) => v / 32768);

describe("EnergyVAD (port of backend/app/audio/vad.py)", () => {
  it("matches the Python estimates second by second", () => {
    const pcm = signal();
    const vad = new EnergyVAD();
    const perSecond: (number | null)[] = [];
    for (let i = 0; i < pcm.length; i += VAD_RATE) {
      vad.feed(toFloat(pcm.subarray(i, i + VAD_RATE)));
      perSecond.push(vad.estimateWpm());
    }
    expect(perSecond).toEqual([null, null, 137.9, 113.8, 124.1, 137.9, 118.2, 129.3, 133.3, 124.1, 127.9, 131.0, 127.3, 118.2]);
    expect(vad.segments()).toEqual([
      [0.5, 2.8],
      [3.7, 6.0],
      [6.9, 9.2],
      [10.1, 12.4],
    ]);
    expect(vad.thresholdDb).toBe(-48);
  });

  it("splitting chunks differently inside a second doesn't change frame timing", () => {
    const vad = new EnergyVAD();
    const f = toFloat(signal(4));
    for (let i = 0; i < f.length; i += 700) vad.feed(f.subarray(i, i + 700));
    expect(vad.t).toBeCloseTo(4, 5);
  });

  it("ignores leading and trailing silence when asked", () => {
    const quiet = new Float32Array(VAD_RATE * 3);
    const speech = toFloat(signal(6)).subarray(Math.floor(0.5 * VAD_RATE), Math.floor(2.8 * VAD_RATE));
    const vad = new EnergyVAD({ envelopeS: 60 });
    vad.feed(quiet);
    vad.feed(speech);
    vad.feed(quiet);
    const trimmed = vad.estimateWpm(60, { trimSilence: true })!;
    const untrimmed = vad.estimateWpm(60)!;
    expect(trimmed).toBeGreaterThan(untrimmed * 2);
    expect(vad.speechSeconds()).toBeCloseTo(2.3, 1);
  });

  it("merges segments separated by less than a quarter second", () => {
    expect(
      mergeSegments([
        [1, 2],
        [0, 0.5],
        [2.1, 3],
        [3.4, 4],
      ]),
    ).toEqual([
      [0, 0.5],
      [1, 3],
      [3.4, 4],
    ]);
  });
});

describe("paceVerdict", () => {
  it("talks about pace only", () => {
    expect(paceVerdict(182).line).toBe("182 wpm. Slow down so each point lands.");
    expect(paceVerdict(148)).toMatchObject({ band: "good" });
    expect(paceVerdict(118)).toMatchObject({ band: "slow" });
    expect(paceVerdict(205)).toMatchObject({ band: "fast" });
    for (const w of [80, 118, 148, 182, 210]) {
      expect(paceVerdict(w).line).not.toMatch(/argument|claim|evidence|structure|filler/i);
    }
  });
});
