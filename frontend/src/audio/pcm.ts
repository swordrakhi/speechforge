/**
 * Audio helpers for the live pipeline. The server expects 16 kHz mono PCM16
 * little-endian, in frames of 1 s (32,000 bytes).
 */

export const TARGET_RATE = 16_000;
export const CHUNK_SAMPLES = TARGET_RATE; // 1 s

/**
 * Streaming resampler to 16 kHz. When downsampling it box-averages a window the
 * width of the rate ratio (a cheap anti-alias low-pass, enough for speech: 48k -> 16k
 * averages 3 samples). When upsampling it linearly interpolates. State carries
 * across blocks, so splitting the input into blocks doesn't change the output.
 */
export class Resampler {
  private pending: Float32Array<ArrayBufferLike> = new Float32Array(0);
  private pos = 0;
  private readonly ratio: number;
  private readonly width: number;

  constructor(
    readonly inRate: number,
    readonly outRate: number = TARGET_RATE,
  ) {
    this.ratio = inRate / outRate;
    this.width = Math.max(1, Math.round(this.ratio));
  }

  process(input: Float32Array): Float32Array {
    if (this.inRate === this.outRate) return input.slice();
    const buf = new Float32Array(this.pending.length + input.length);
    buf.set(this.pending);
    buf.set(input, this.pending.length);

    const out: number[] = [];
    if (this.ratio >= 1.5) {
      const w = this.width;
      while (Math.floor(this.pos) + w <= buf.length) {
        const i0 = Math.floor(this.pos);
        let sum = 0;
        for (let j = 0; j < w; j++) sum += buf[i0 + j];
        out.push(sum / w);
        this.pos += this.ratio;
      }
    } else {
      while (Math.floor(this.pos) + 1 < buf.length) {
        const i0 = Math.floor(this.pos);
        const frac = this.pos - i0;
        out.push(buf[i0] + (buf[i0 + 1] - buf[i0]) * frac);
        this.pos += this.ratio;
      }
    }
    const consumed = Math.min(Math.floor(this.pos), buf.length);
    this.pending = buf.slice(consumed);
    this.pos -= consumed;
    return Float32Array.from(out);
  }
}

export function floatToInt16(input: Float32Array): Int16Array {
  const out = new Int16Array(input.length);
  for (let i = 0; i < input.length; i++) {
    const s = Math.max(-1, Math.min(1, input[i]));
    out[i] = s < 0 ? Math.round(s * 0x8000) : Math.round(s * 0x7fff);
  }
  return out;
}

export function rms(input: Float32Array): number {
  if (input.length === 0) return 0;
  let sum = 0;
  for (let i = 0; i < input.length; i++) sum += input[i] * input[i];
  return Math.sqrt(sum / input.length);
}

/** Collects Int16 samples and emits fixed-size chunks (ArrayBuffer, ready for ws.send). */
export class ChunkAssembler {
  private buf: Int16Array<ArrayBuffer>;
  private n = 0;

  constructor(
    private readonly onChunk: (pcm: ArrayBuffer) => void,
    readonly chunkSamples: number = CHUNK_SAMPLES,
  ) {
    this.buf = new Int16Array(chunkSamples);
  }

  push(samples: Int16Array): void {
    let i = 0;
    while (i < samples.length) {
      const take = Math.min(this.chunkSamples - this.n, samples.length - i);
      this.buf.set(samples.subarray(i, i + take), this.n);
      this.n += take;
      i += take;
      if (this.n === this.chunkSamples) {
        this.onChunk(this.buf.buffer);
        this.buf = new Int16Array(this.chunkSamples);
        this.n = 0;
      }
    }
  }

  /** Emit whatever is buffered (the tail of the recording). */
  flush(): void {
    if (this.n === 0) return;
    this.onChunk(this.buf.slice(0, this.n).buffer);
    this.buf = new Int16Array(this.chunkSamples);
    this.n = 0;
  }
}

/** Perceptual 0-1 level for a meter from a linear RMS (about -60 dBFS to 0 dBFS). */
export function levelFromRms(value: number): number {
  if (value <= 0) return 0;
  const db = 20 * Math.log10(value);
  return Math.max(0, Math.min(1, (db + 60) / 60));
}
