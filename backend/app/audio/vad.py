"""Streaming energy-based voice activity detection.

Wispr Flow returns no word timestamps, so timing comes from the audio
itself. The detector works on 20 ms frames: a frame counts as speech when
its energy is 12 dB above an adaptive noise floor (the 10th percentile of
the last 10 s), clamped to the range [-48, -28] dBFS. A hangover keeps word
endings from being cut off. The resulting speech segments feed the shared
`speechforge_ml.features.prosody_features`, the same function used on
simulated segments during training.

The live words-per-minute estimate counts syllable nuclei (energy peaks)
before any transcript exists, at about 1.45 syllables per English word.
"""

from __future__ import annotations

from collections import deque

import numpy as np

from speechforge_ml.features import Segment, merge_segments

from .pcm import SAMPLE_RATE, samples

SYLLABLES_PER_WORD = 1.45


class EnergyVAD:
    def __init__(self, rate: int = SAMPLE_RATE, frame_ms: int = 20, hangover_ms: int = 160, min_speech_ms: int = 60):
        self.rate = rate
        self.frame = rate * frame_ms // 1000
        self.frame_s = frame_ms / 1000.0
        self.hangover_s = hangover_ms / 1000.0
        self.min_speech_s = min_speech_ms / 1000.0
        self._carry = np.empty(0, dtype=np.float32)
        self._history: deque[float] = deque(maxlen=int(10.0 / self.frame_s))
        self._envelope: deque[tuple[float, float, bool]] = deque(maxlen=int(20.0 / self.frame_s))
        self.t = 0.0
        self.level = 0.0
        self.threshold_db = -40.0
        self._in_speech = False
        self._seg_start = 0.0
        self._last_voiced = 0.0
        self._segments: list[Segment] = []

    def feed(self, pcm: bytes) -> None:
        x = np.concatenate([self._carry, samples(pcm).astype(np.float32) / 32768.0])
        n = x.size // self.frame
        self._carry = x[n * self.frame :]
        if n == 0:
            return
        frames = x[: n * self.frame].reshape(n, self.frame)
        energy_db = 10.0 * np.log10(np.mean(frames * frames, axis=1) + 1e-10)
        self._history.extend(energy_db.tolist())
        floor = float(np.percentile(np.fromiter(self._history, dtype=np.float32), 10))
        self.threshold_db = float(np.clip(floor + 12.0, -48.0, -28.0))
        voiced = energy_db > self.threshold_db

        for i in range(n):
            t = self.t + i * self.frame_s
            if voiced[i]:
                if not self._in_speech:
                    self._in_speech = True
                    self._seg_start = t
                self._last_voiced = t + self.frame_s
            elif self._in_speech and t - self._last_voiced > self.hangover_s:
                self._close()
            self._envelope.append((t, float(energy_db[i]), bool(voiced[i])))
        self.t += n * self.frame_s
        tail = frames[-min(5, n):]
        tail_db = 10.0 * np.log10(float(np.mean(tail * tail)) + 1e-10)
        self.level = float(np.clip((tail_db + 60.0) / 60.0, 0.0, 1.0))

    def _close(self) -> None:
        if self._last_voiced - self._seg_start >= self.min_speech_s:
            self._segments.append((round(self._seg_start, 3), round(self._last_voiced, 3)))
        self._in_speech = False

    def segments(self) -> list[Segment]:
        segs = list(self._segments)
        if self._in_speech and self._last_voiced - self._seg_start >= self.min_speech_s:
            segs.append((round(self._seg_start, 3), round(self._last_voiced, 3)))
        return merge_segments(segs)

    def speech_ratio(self) -> float:
        segs = self.segments()
        if not segs:
            return 0.0
        span = segs[-1][1] - segs[0][0]
        return sum(e - s for s, e in segs) / span if span > 0 else 0.0

    def ends_in_silence(self, window_s: float = 0.3) -> bool:
        """True when the most recent audio is silent: a safe point to cut a transcription chunk."""
        return not self._in_speech or self.t - self._last_voiced >= window_s

    def estimate_wpm(self, window_s: float = 15.0) -> float | None:
        """Words-per-minute over the last window_s seconds, estimated from syllable nuclei."""
        if self.t < 3.0 or not self._envelope:
            return None
        env = [(t, e, v) for t, e, v in self._envelope if t >= self.t - window_s]
        if len(env) < 10:
            return None
        e = np.array([x[1] for x in env])
        smooth = np.convolve(e, np.ones(3) / 3.0, mode="same")
        peaks, last_peak = 0, -10
        for i in range(2, len(smooth) - 1):
            if not env[i][2]:
                continue
            if smooth[i] > smooth[i - 1] and smooth[i] >= smooth[i + 1] and i - last_peak >= 5:
                dip = smooth[max(0, i - 8) : i].min()
                if smooth[i] - dip >= 3.0:
                    peaks += 1
                    last_peak = i
        elapsed = env[-1][0] - env[0][0] + self.frame_s
        if elapsed <= 0 or not any(v for *_, v in env):
            return 0.0
        return round(peaks / SYLLABLES_PER_WORD / (elapsed / 60.0), 1)
