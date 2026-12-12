/**
 * Browser port of backend/app/audio/vad.py (EnergyVAD), so the landing page's live
 * pace readout uses the same method as the app's server: 20 ms frames, speech when a
 * frame is 12 dB above an adaptive noise floor (10th percentile of the last 10 s,
 * clamped to [-48, -28] dBFS), and words per minute estimated from syllable nuclei
 * (energy peaks) at 1.45 syllables per English word.
 *
 * Feed it 16 kHz mono audio in 1 s chunks, as the browser streams it to the server:
 * the noise floor is recomputed once per chunk, exactly as in Python.
 */

export const VAD_RATE = 16_000;
export const SYLLABLES_PER_WORD = 1.45;
/** Gaps shorter than this are part of continuous speech (speechforge_ml.features.MIN_PAUSE_S). */
export const MIN_PAUSE_S = 0.25;
/** Ideal speaking rate, shared with the app's pace meter and the model's features. */
export const IDEAL_WPM: readonly [number, number] = [130, 165];

export type Segment = [number, number];

interface Frame {
  t: number;
  db: number;
  voiced: boolean;
}

export interface VadOptions {
  rate?: number;
  frameMs?: number;
  hangoverMs?: number;
  minSpeechMs?: number;
  /** Seconds of frame history kept for estimateWpm (the server keeps 20 s). */
  envelopeS?: number;
}

const round3 = (x: number) => Math.round(x * 1000) / 1000;

/** numpy.percentile with linear interpolation. */
function percentile(values: number[], q: number): number {
  const s = [...values].sort((a, b) => a - b);
  const pos = (q / 100) * (s.length - 1);
  const lo = Math.floor(pos);
  const hi = Math.ceil(pos);
  return s[lo] + (s[hi] - s[lo]) * (pos - lo);
}

export function mergeSegments(segments: Segment[], minPause = MIN_PAUSE_S): Segment[] {
  const segs = segments.filter(([s, e]) => e > s).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const merged: Segment[] = [];
  for (const [s, e] of segs) {
    const last = merged[merged.length - 1];
    if (last && s - last[1] < minPause) last[1] = Math.max(last[1], e);
    else merged.push([s, e]);
  }
  return merged;
}

export class EnergyVAD {
  readonly frame: number;
  readonly frameS: number;
  private readonly hangoverS: number;
  private readonly minSpeechS: number;
  private readonly historyMax: number;
  private readonly envelopeMax: number;
  private carry: Float32Array = new Float32Array(0);
  private history: number[] = [];
  private envelope: Frame[] = [];
  private inSpeech = false;
  private segStart = 0;
  private lastVoiced = 0;
  private closed: Segment[] = [];
  t = 0;
  level = 0;
  thresholdDb = -40;

  constructor({ rate = VAD_RATE, frameMs = 20, hangoverMs = 160, minSpeechMs = 60, envelopeS = 20 }: VadOptions = {}) {
    this.frame = Math.floor((rate * frameMs) / 1000);
    this.frameS = frameMs / 1000;
    this.hangoverS = hangoverMs / 1000;
    this.minSpeechS = minSpeechMs / 1000;
    this.historyMax = Math.floor(10 / this.frameS);
    this.envelopeMax = Math.floor(envelopeS / this.frameS);
  }

  /** Samples in [-1, 1] at 16 kHz. */
  feed(samples: Float32Array): void {
    const x = new Float32Array(this.carry.length + samples.length);
    x.set(this.carry);
    x.set(samples, this.carry.length);
    const n = Math.floor(x.length / this.frame);
    this.carry = x.slice(n * this.frame);
    if (n === 0) return;

    const energyDb: number[] = [];
    for (let f = 0; f < n; f++) {
      let sum = 0;
      for (let i = f * this.frame; i < (f + 1) * this.frame; i++) sum += x[i] * x[i];
      energyDb.push(10 * Math.log10(sum / this.frame + 1e-10));
    }
    this.history.push(...energyDb);
    if (this.history.length > this.historyMax) this.history.splice(0, this.history.length - this.historyMax);
    const floor = percentile(this.history, 10);
    this.thresholdDb = Math.min(-28, Math.max(-48, floor + 12));

    for (let i = 0; i < n; i++) {
      const t = this.t + i * this.frameS;
      const voiced = energyDb[i] > this.thresholdDb;
      if (voiced) {
        if (!this.inSpeech) {
          this.inSpeech = true;
          this.segStart = t;
        }
        this.lastVoiced = t + this.frameS;
      } else if (this.inSpeech && t - this.lastVoiced > this.hangoverS) {
        this.close();
      }
      this.envelope.push({ t, db: energyDb[i], voiced });
    }
    if (this.envelope.length > this.envelopeMax) this.envelope.splice(0, this.envelope.length - this.envelopeMax);
    this.t += n * this.frameS;

    const tailFrames = Math.min(5, n);
    let sum = 0;
    for (let i = (n - tailFrames) * this.frame; i < n * this.frame; i++) sum += x[i] * x[i];
    const tailDb = 10 * Math.log10(sum / (tailFrames * this.frame) + 1e-10);
    this.level = Math.min(1, Math.max(0, (tailDb + 60) / 60));
  }

  private close(): void {
    if (this.lastVoiced - this.segStart >= this.minSpeechS) this.closed.push([round3(this.segStart), round3(this.lastVoiced)]);
    this.inSpeech = false;
  }

  segments(): Segment[] {
    const segs: Segment[] = this.closed.map(([s, e]) => [s, e]);
    if (this.inSpeech && this.lastVoiced - this.segStart >= this.minSpeechS) {
      segs.push([round3(this.segStart), round3(this.lastVoiced)]);
    }
    return mergeSegments(segs);
  }

  /** Seconds of detected speech so far. */
  speechSeconds(): number {
    return this.segments().reduce((sum, [s, e]) => sum + (e - s), 0);
  }

  /**
   * Words per minute over the last windowS seconds, estimated from syllable nuclei.
   * With trimSilence, the window is cut to the first and last voiced frames, so the
   * silence before someone starts and after they finish doesn't count as slow speech.
   */
  estimateWpm(windowS = 15, { trimSilence = false } = {}): number | null {
    if (this.t < 3 || this.envelope.length === 0) return null;
    let env = this.envelope.filter((f) => f.t >= this.t - windowS);
    if (trimSilence) {
      const first = env.findIndex((f) => f.voiced);
      if (first < 0) return 0;
      let last = env.length - 1;
      while (!env[last].voiced) last--;
      env = env.slice(first, last + 1);
    }
    if (env.length < 10) return null;

    const e = env.map((f) => f.db);
    const smooth = e.map((_, i) => ((e[i - 1] ?? 0) + e[i] + (e[i + 1] ?? 0)) / 3);
    let peaks = 0;
    let lastPeak = -10;
    for (let i = 2; i < smooth.length - 1; i++) {
      if (!env[i].voiced) continue;
      if (smooth[i] > smooth[i - 1] && smooth[i] >= smooth[i + 1] && i - lastPeak >= 5) {
        const dip = Math.min(...smooth.slice(Math.max(0, i - 8), i));
        if (smooth[i] - dip >= 3) {
          peaks += 1;
          lastPeak = i;
        }
      }
    }
    const elapsed = env[env.length - 1].t - env[0].t + this.frameS;
    if (elapsed <= 0 || !env.some((f) => f.voiced)) return 0;
    return Math.round((peaks / SYLLABLES_PER_WORD / (elapsed / 60)) * 10) / 10;
  }
}

/** Pace-only verdict for the landing demo. It judges speed and nothing else. */
export function paceVerdict(wpm: number): { band: "slow" | "good" | "fast"; line: string } {
  const n = Math.round(wpm);
  if (n < 100) return { band: "slow", line: `${n} wpm. Too slow. Pick up the pace so the room stays with you.` };
  if (n < IDEAL_WPM[0]) return { band: "slow", line: `${n} wpm. A touch slow. Close the gaps between points.` };
  if (n <= IDEAL_WPM[1]) return { band: "good", line: `${n} wpm. Right in the band. Hold that pace when the nerves hit.` };
  if (n <= 190) return { band: "fast", line: `${n} wpm. Slow down so each point lands.` };
  return { band: "fast", line: `${n} wpm. Way too fast. Take a breath at every full stop.` };
}
