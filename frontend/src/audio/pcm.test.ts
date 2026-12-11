import { describe, expect, it } from "vitest";

import { ChunkAssembler, floatToInt16, levelFromRms, Resampler, rms } from "./pcm";

function sine(freq: number, rate: number, seconds: number): Float32Array {
  const n = Math.round(rate * seconds);
  return Float32Array.from({ length: n }, (_, i) => 0.5 * Math.sin((2 * Math.PI * freq * i) / rate));
}

describe("Resampler", () => {
  it("produces 16 kHz output from 48 kHz input, independent of block size", () => {
    const input = sine(220, 48_000, 1);
    const whole = new Resampler(48_000).process(input);

    const r = new Resampler(48_000);
    const parts: number[] = [];
    for (let i = 0; i < input.length; i += 2048) parts.push(...r.process(input.subarray(i, i + 2048)));

    expect(whole.length).toBe(16_000);
    expect(parts.length).toBe(16_000);
    expect(Math.max(...parts.map((v, i) => Math.abs(v - whole[i])))).toBeLessThan(1e-6);
  });

  it("handles 44.1 kHz with the right length and preserves a low tone", () => {
    const out = new Resampler(44_100).process(sine(200, 44_100, 1));
    expect(Math.abs(out.length - 16_000)).toBeLessThanOrEqual(2);
    expect(rms(out)).toBeGreaterThan(0.33); // 0.5 / sqrt(2) = 0.354 before smoothing
  });

  it("attenuates content above the new Nyquist frequency", () => {
    const out = new Resampler(48_000).process(sine(15_000, 48_000, 0.5));
    expect(rms(out)).toBeLessThan(0.1);
  });

  it("upsamples by interpolation and passes 16 kHz through", () => {
    expect(new Resampler(8_000).process(sine(100, 8_000, 1)).length).toBeGreaterThanOrEqual(15_998);
    const same = sine(100, 16_000, 0.1);
    expect(new Resampler(16_000).process(same)).toEqual(same);
  });
});

describe("floatToInt16", () => {
  it("scales and clips", () => {
    expect(Array.from(floatToInt16(Float32Array.from([0, 1, -1, 2, -2, 0.5])))).toEqual([
      0, 32767, -32768, 32767, -32768, 16384,
    ]);
  });
});

describe("ChunkAssembler", () => {
  it("emits exact 1 s chunks and a short tail on flush", () => {
    const chunks: ArrayBuffer[] = [];
    const a = new ChunkAssembler((c) => chunks.push(c));
    for (let i = 0; i < 20; i++) a.push(new Int16Array(2000).fill(i));
    expect(chunks.map((c) => c.byteLength)).toEqual([32_000, 32_000]);
    a.flush();
    expect(chunks.map((c) => c.byteLength)).toEqual([32_000, 32_000, 16_000]);
    expect(new Int16Array(chunks[1])[0]).toBe(8);
    a.flush();
    expect(chunks).toHaveLength(3);
  });
});

describe("levelFromRms", () => {
  it("maps dBFS to 0-1", () => {
    expect(levelFromRms(0)).toBe(0);
    expect(levelFromRms(1)).toBe(1);
    expect(levelFromRms(0.001)).toBeCloseTo(0, 5);
    expect(levelFromRms(0.0316)).toBeCloseTo(0.5, 1);
  });
});
