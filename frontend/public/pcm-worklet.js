// Captures mono Float32 audio off the audio thread and posts it in 2048-frame
// blocks. Resampling to 16 kHz and Int16 conversion happen on the main thread
// (src/audio/pcm.ts) so that logic is unit-tested.
class PcmCapture extends AudioWorkletProcessor {
  constructor() {
    super();
    this.size = 2048;
    this.buf = new Float32Array(this.size);
    this.n = 0;
    this.port.onmessage = (e) => {
      if (e.data === "flush") {
        if (this.n > 0) this.port.postMessage(this.buf.slice(0, this.n));
        this.n = 0;
        this.port.postMessage({ type: "flushed" });
      }
    };
  }

  process(inputs) {
    const ch = inputs[0] && inputs[0][0];
    if (ch) {
      for (let i = 0; i < ch.length; i++) {
        this.buf[this.n++] = ch[i];
        if (this.n === this.size) {
          this.port.postMessage(this.buf, [this.buf.buffer]);
          this.buf = new Float32Array(this.size);
          this.n = 0;
        }
      }
    }
    return true;
  }
}

registerProcessor("pcm-capture", PcmCapture);
