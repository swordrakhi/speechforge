import { ChunkAssembler, floatToInt16, levelFromRms, Resampler, rms } from "./pcm";

export class MicError extends Error {
  readonly kind: "unsupported" | "denied" | "unavailable";

  constructor(kind: MicError["kind"], message: string) {
    super(message);
    this.name = "MicError";
    this.kind = kind;
  }
}

export interface MicHandlers {
  /** 1 s of 16 kHz mono PCM16 (the last chunk may be shorter). */
  onChunk: (pcm: ArrayBuffer) => void;
  /** 0-1 perceptual input level, about 12 times a second. */
  onLevel?: (level: number) => void;
}

const LEVEL_INTERVAL_MS = 80;

/**
 * Microphone -> AudioWorklet -> 16 kHz Int16 chunks.
 *
 * Chrome and Safari let us ask for a 16 kHz AudioContext directly (the browser
 * resamples with a proper filter). Firefox refuses to connect a mic stream to a
 * context running at a different rate, so we fall back to the device rate and
 * resample ourselves.
 */
export class MicStreamer {
  private stream: MediaStream | null = null;
  private ctx: AudioContext | null = null;
  private node: AudioWorkletNode | null = null;
  private assembler: ChunkAssembler | null = null;
  private lastLevelAt = 0;

  get sampleRate(): number | null {
    return this.ctx?.sampleRate ?? null;
  }

  async start(handlers: MicHandlers): Promise<void> {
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
        throw new MicError("denied", "Microphone access was blocked. Allow it in your browser's site settings and try again.");
      }
      throw new MicError("unavailable", "No microphone was found, or it's in use by another app.");
    }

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
    const node = new AudioWorkletNode(ctx, "pcm-capture", { numberOfInputs: 1, numberOfOutputs: 1, channelCount: 1 });
    this.node = node;

    const resampler = new Resampler(ctx.sampleRate);
    this.assembler = new ChunkAssembler(handlers.onChunk);
    node.port.onmessage = (e: MessageEvent<Float32Array | { type: string }>) => {
      if (!(e.data instanceof Float32Array)) return;
      const now = performance.now();
      if (handlers.onLevel && now - this.lastLevelAt >= LEVEL_INTERVAL_MS) {
        this.lastLevelAt = now;
        handlers.onLevel(levelFromRms(rms(e.data)));
      }
      this.assembler?.push(floatToInt16(resampler.process(e.data)));
    };

    // A silent sink keeps the graph pulling audio through the worklet in every browser.
    const sink = ctx.createGain();
    sink.gain.value = 0;
    source.connect(node).connect(sink).connect(ctx.destination);
    if (ctx.state === "suspended") await ctx.resume();
  }

  /** Stop recording. Resolves once the buffered tail has been emitted via onChunk. */
  async stop(): Promise<void> {
    const node = this.node;
    if (node) {
      await new Promise<void>((resolve) => {
        const timer = window.setTimeout(resolve, 250);
        node.port.addEventListener("message", (e: MessageEvent) => {
          if ((e.data as { type?: string })?.type === "flushed") {
            window.clearTimeout(timer);
            resolve();
          }
        });
        node.port.postMessage("flush");
      });
    }
    this.assembler?.flush();
    this.release();
  }

  /** Drop everything without emitting the tail. */
  release(): void {
    this.node?.port.close();
    this.node?.disconnect();
    this.stream?.getTracks().forEach((t) => t.stop());
    void this.ctx?.close().catch(() => undefined);
    this.node = null;
    this.stream = null;
    this.ctx = null;
    this.assembler = null;
  }
}
