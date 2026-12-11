"""PCM helpers. Live audio is 16 kHz, mono, signed 16-bit little-endian, in 1-second chunks."""

from __future__ import annotations

import io
import math
import wave

import numpy as np

SAMPLE_RATE = 16_000
SAMPLE_WIDTH = 2
CHUNK_BYTES = SAMPLE_RATE * SAMPLE_WIDTH  # 1 second


def samples(pcm: bytes) -> np.ndarray:
    return np.frombuffer(pcm[: len(pcm) - len(pcm) % 2], dtype="<i2")


def duration_s(pcm: bytes, rate: int = SAMPLE_RATE) -> float:
    return len(pcm) / (SAMPLE_WIDTH * rate)


def rms(pcm: bytes) -> float:
    """Root-mean-square level in [0, 1]."""
    x = samples(pcm).astype(np.float32) / 32768.0
    return float(math.sqrt(float(np.mean(x * x)))) if x.size else 0.0


def pcm_to_wav(pcm: bytes, rate: int = SAMPLE_RATE) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(SAMPLE_WIDTH)
        w.setframerate(rate)
        w.writeframes(pcm)
    return buf.getvalue()


def resample(pcm: bytes, src_rate: int, dst_rate: int) -> bytes:
    if src_rate == dst_rate:
        return pcm
    x = samples(pcm).astype(np.float32)
    if x.size == 0:
        return b""
    n_out = int(round(x.size * dst_rate / src_rate))
    t_out = np.arange(n_out, dtype=np.float64) * (src_rate / dst_rate)
    y = np.interp(t_out, np.arange(x.size, dtype=np.float64), x)
    return np.clip(np.round(y), -32768, 32767).astype("<i2").tobytes()


def wav_to_pcm16k(data: bytes) -> bytes:
    """Decode a PCM WAV file (any rate, 8/16/24/32-bit, mono or multi-channel) into 16 kHz mono int16."""
    with wave.open(io.BytesIO(data), "rb") as w:
        n_ch, width, rate = w.getnchannels(), w.getsampwidth(), w.getframerate()
        raw = w.readframes(w.getnframes())
    if width == 1:
        x = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) * 256.0
    elif width == 2:
        x = np.frombuffer(raw, dtype="<i2").astype(np.float32)
    elif width == 3:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
        ints = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16))
        ints = np.where(ints & 0x800000, ints - 0x1000000, ints)
        x = ints.astype(np.float32) / 256.0
    elif width == 4:
        x = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 65536.0
    else:
        raise ValueError(f"unsupported sample width {width}")
    if n_ch > 1:
        x = x.reshape(-1, n_ch).mean(axis=1)
    pcm = np.clip(np.round(x), -32768, 32767).astype("<i2").tobytes()
    return resample(pcm, rate, SAMPLE_RATE)
