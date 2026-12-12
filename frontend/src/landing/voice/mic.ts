import { ChunkAssembler, floatToInt16, levelFromRms, Resampler } from "../../audio/pcm";

export type MicFailure = "insecure" | "unsupported" | "denied" | "unavailable";

export class MicError extends Error {
  constructor(
    readonly kind: MicFailure,
    message: string,
  ) {
    super(message);
    this.name = "MicError";
  }
}

/** What the wave reads every animation frame. All values 0-1. */
export interface VoiceSignal {
  level: number;
  low: number;
  mid: number;
  high: number;
}

/**
 * Microphone capture for the landing demo. Audio never leaves the browser: it is
 * resampled to 16 kHz and quantised to 16-bit exactly as the app streams it to the
 * server, then handed to onSecond in 1 s chunks for the pace estimate. An
 * AnalyserNode on the same source feeds the wave.
 */
export class VoiceInput {
  private stream: MediaStream | null = null;
  private ctx: AudioContext | null = null;
  private analyser: AnalyserNode | null = null;
  private node: AudioWorkletNode | null = null;
  private time: Float32Array<ArrayBuffer> = new Float32Array(1024);
  private freq: Uint8Array<ArrayBuffer> = new Uint8Array(512);
  private assembler: ChunkAssembler | null = null;

  async start(onSecond: (samples: Float32Array) => void): Promise<void> {
    if (!window.isSecureContext) {
      throw new MicError("insecure", "The microphone only works over HTTPS or on localhost.");
    }
    if (!navigator.mediaDevices?.getUserMedia || typeof AudioWorkletNode === "undefined") {
      throw new MicError("unsupported", "This browser can't record audio. Try a recent Chrome, Edge, Firefox or Safari.");
    }
    try {
      this.stream = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      });
    } catch (err) {
      const name = err instanceof DOMException ? err.name : "";
      if (name === "NotAllowedError" || name === "SecurityError") {
        throw new MicError("denied", "Microphone access is blocked. Allow it in your browser's site settings, then try again.");
      }
      throw new MicError("unavailable", "No microphone found, or another app is using it.");
    }

    // Same approach as the app's recorder: ask for 16 kHz, fall back to the device rate.
    let ctx = new AudioContext({ sampleRate: 16_000 });
    let source: MediaStreamAudioSourceNode;
    try {
      source = ctx.createMediaStreamSource(this.stream);
    } catch {
      await ctx.close();
      ctx = new AudioContext();
      source = ctx.createMediaStreamSource(this.stream);
    }
    this.ctx = ctx;
    await ctx.audioWorklet.addModule(`${import.meta.env.BASE_URL}pcm-worklet.js`);

    const analyser = ctx.createAnalyser();
    analyser.fftSize = 1024;
    analyser.smoothingTimeConstant = 0.55;
    source.connect(analyser);
    this.analyser = analyser;
    this.time = new Float32Array(analyser.fftSize);
    this.freq = new Uint8Array(analyser.frequencyBinCount);

    const node = new AudioWorkletNode(ctx, "pcm-capture", { numberOfInputs: 1, numberOfOutputs: 1, channelCount: 1 });
    const mute = ctx.createGain();
    mute.gain.value = 0;
    source.connect(node).connect(mute).connect(ctx.destination);
    this.node = node;

    const resampler = new Resampler(ctx.sampleRate);
    this.assembler = new ChunkAssembler((buf) => onSecond(Float32Array.from(new Int16Array(buf), (v) => v / 32768)));
    node.port.onmessage = (e: MessageEvent<Float32Array | { type: string }>) => {
      if (e.data instanceof Float32Array) this.assembler?.push(floatToInt16(resampler.process(e.data)));
    };
    if (ctx.state === "suspended") await ctx.resume();
  }

  /** Current level and three speech bands, for the wave. */
  read(out: VoiceSignal): VoiceSignal {
    const a = this.analyser;
    if (!a || !this.ctx) return Object.assign(out, { level: 0, low: 0, mid: 0, high: 0 });
    a.getFloatTimeDomainData(this.time);
    let sum = 0;
    for (let i = 0; i < this.time.length; i++) sum += this.time[i] * this.time[i];
    out.level = levelFromRms(Math.sqrt(sum / this.time.length));

    a.getByteFrequencyData(this.freq);
    const hz = this.ctx.sampleRate / a.fftSize;
    const band = (lo: number, hi: number) => {
      const from = Math.max(1, Math.round(lo / hz));
      const to = Math.min(this.freq.length - 1, Math.round(hi / hz));
      let s = 0;
      for (let i = from; i <= to; i++) s += this.freq[i];
      return s / ((to - from + 1) * 255);
    };
    out.low = band(80, 300);
    out.mid = band(300, 1200);
    out.high = band(1200, 4000);
    return out;
  }

  async stop(): Promise<void> {
    this.node?.port.close();
    this.node?.disconnect();
    this.stream?.getTracks().forEach((t) => t.stop());
    await this.ctx?.close().catch(() => undefined);
    this.node = null;
    this.analyser = null;
    this.ctx = null;
    this.stream = null;
    this.assembler = null;
  }
}
