import type { VoiceSignal } from "../voice/mic";

/** Columns across the wave and rows of history. 64 rows at 12 a second is about 5 s of sound. */
export const COLS = 96;
export const ROWS = 64;
export const ROW_RATE = 12;

/**
 * Height field for the hero wave. Row 0 is now and follows the voice every frame;
 * every 1/12 s it freezes and slides back, so the sheet is a record of the last few
 * seconds: speech rises into ridges, pauses lie flat.
 */
export class WaveField {
  readonly heights = new Float32Array(COLS * ROWS);
  /** Progress toward the next row, 0-1, so the history scrolls smoothly. */
  frac = 0;
  /** Smoothed loudness, 0-1. */
  energy = 0;
  private acc = 0;
  private t = 0;
  private bands = [0, 0, 0];

  step(dt: number, input: VoiceSignal, { ripple = true } = {}): void {
    this.t += dt;
    const amp = Math.pow(Math.min(1, Math.max(0, (input.level - 0.2) / 0.5)), 1.25);
    const k = amp > this.energy ? 1 - Math.exp(-dt / 0.035) : 1 - Math.exp(-dt / 0.16);
    this.energy += (amp - this.energy) * k;
    const kb = 1 - Math.exp(-dt / 0.08);
    this.bands[0] += (input.low - this.bands[0]) * kb;
    this.bands[1] += (input.mid - this.bands[1]) * kb;
    this.bands[2] += (input.high - this.bands[2]) * kb;

    this.acc += dt * ROW_RATE;
    while (this.acc >= 1) {
      this.acc -= 1;
      this.heights.copyWithin(COLS, 0, COLS * (ROWS - 1));
    }
    this.frac = this.acc;
    this.writeFront(ripple);
  }

  /** Fill the history with a few seconds of a signal at once (first paint, reduced motion). */
  prefill(signalAt: (t: number) => VoiceSignal, seconds = ROWS / ROW_RATE): void {
    const dt = 1 / 60;
    for (let s = 0; s < seconds; s += dt) this.step(dt, signalAt(this.t + dt));
  }

  private writeFront(ripple: boolean): void {
    const [low, mid, high] = this.bands;
    const e = this.energy;
    const t = this.t;
    for (let c = 0; c < COLS; c++) {
      const x = c / (COLS - 1);
      const u = x * 2 - 1;
      const win = Math.pow(1 - u * u, 3);
      const wave =
        (0.35 + low) * Math.sin(2 * Math.PI * 1.15 * x + t * 2.1) * 0.5 +
        (0.25 + mid) * Math.sin(2 * Math.PI * 2.7 * x - t * 3.3) * 0.32 +
        (0.15 + high) * Math.sin(2 * Math.PI * 5.9 * x + t * 5.2) * 0.18;
      const idle = ripple ? 0.012 * Math.sin(2 * Math.PI * 3 * x + t * 1.4) : 0;
      this.heights[c] = win * (e * (0.62 + 0.38 * wave) + idle);
    }
  }
}

/**
 * A synthetic, speech-shaped signal for the wave before anyone presses Try it:
 * about 4 syllables a second in phrases of 2.6 s with 0.9 s pauses. It is labelled
 * on the page as a demo pattern, never presented as a real voice.
 */
export function demoSignal(t: number, out: VoiceSignal = { level: 0, low: 0, mid: 0, high: 0 }): VoiceSignal {
  const phraseLen = 2.6;
  const cycle = phraseLen + 0.9;
  const inPhrase = t % cycle;
  const phrase = Math.floor(t / cycle);
  let env = 0;
  let syll = 0;
  if (inPhrase < phraseLen) {
    const slot = 0.235;
    syll = Math.floor(inPhrase / slot);
    const p = (inPhrase % slot) / 0.17;
    env = p < 1 ? Math.sin(Math.PI * p) : 0;
  }
  const h = Math.abs(Math.sin((phrase * 31 + syll) * 12.9898) * 43758.5453) % 1;
  out.level = 0.2 + env * (0.42 + 0.22 * h);
  out.low = 0.35 + 0.3 * env;
  out.mid = 0.25 + 0.45 * env * h;
  out.high = 0.1 + 0.35 * env * (1 - h);
  return out;
}
