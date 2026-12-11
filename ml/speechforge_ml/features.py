"""Prosody (timing) features shared by training and live inference.

During corpus generation the speech/silence segments come from the pacing
simulator. Live, they come from the backend's voice-activity detector running
on the user's microphone audio. Either way, the same function turns them into
the model's 12-dimensional prosody vector.

Wispr Flow returns no word-level timestamps, so every feature here is
computed from audio segments plus word and sentence counts alone.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence

PROSODY_FEATURES: tuple[str, ...] = (
    "duration_min",
    "wpm",
    "articulation_wpm",
    "speech_ratio",
    "pauses_per_min",
    "mean_pause_s",
    "p90_pause_s",
    "long_pauses_per_min",
    "segment_cv",
    "words_per_sentence",
    "pauses_per_sentence",
    "mean_segment_s",
)

MIN_PAUSE_S = 0.25  # gaps shorter than this are part of continuous speech
LONG_PAUSE_S = 2.0
IDEAL_WPM = (130.0, 165.0)
IDEAL_SPEECH_RATIO = (0.70, 0.90)

Segment = tuple[float, float]


def merge_segments(segments: Iterable[Segment], min_pause: float = MIN_PAUSE_S) -> list[Segment]:
    segs = sorted((float(s), float(e)) for s, e in segments if e > s)
    merged: list[list[float]] = []
    for s, e in segs:
        if merged and s - merged[-1][1] < min_pause:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return [(s, e) for s, e in merged]


def _percentile(values: Sequence[float], q: float) -> float:
    if not values:
        return 0.0
    vals = sorted(values)
    k = (len(vals) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    return vals[lo] + (vals[hi] - vals[lo]) * (k - lo)


def prosody_features(segments: Iterable[Segment], n_words: int, n_sentences: int) -> dict[str, float]:
    """Timing features from speech segments (seconds) and transcript counts.

    Leading and trailing silence is ignored: duration runs from the first
    speech onset to the last offset.
    """
    segs = merge_segments(segments)
    n_sentences = max(1, n_sentences)
    if not segs or n_words <= 0:
        return dict.fromkeys(PROSODY_FEATURES, 0.0)

    duration = max(segs[-1][1] - segs[0][0], 1e-3)
    seg_durs = [e - s for s, e in segs]
    speech = sum(seg_durs)
    pauses = [segs[i + 1][0] - segs[i][1] for i in range(len(segs) - 1)]
    dmin = duration / 60.0
    mean_seg = speech / len(segs)
    if len(seg_durs) > 1:
        var = sum((d - mean_seg) ** 2 for d in seg_durs) / (len(seg_durs) - 1)
        seg_cv = math.sqrt(var) / max(mean_seg, 1e-6)
    else:
        seg_cv = 0.0

    return {
        "duration_min": dmin,
        "wpm": n_words / dmin,
        "articulation_wpm": n_words / max(speech / 60.0, 1e-6),
        "speech_ratio": speech / duration,
        "pauses_per_min": len(pauses) / dmin,
        "mean_pause_s": sum(pauses) / len(pauses) if pauses else 0.0,
        "p90_pause_s": _percentile(pauses, 0.9),
        "long_pauses_per_min": sum(1 for p in pauses if p >= LONG_PAUSE_S) / dmin,
        "segment_cv": seg_cv,
        "words_per_sentence": n_words / n_sentences,
        "pauses_per_sentence": len(pauses) / n_sentences,
        "mean_segment_s": mean_seg,
    }


def feature_vector(features: dict[str, float]) -> list[float]:
    return [float(features.get(k, 0.0)) for k in PROSODY_FEATURES]


def segments_from_text(n_words: int, n_sentences: int, duration_s: float, pause_s: float = 0.45) -> list[Segment]:
    """Approximate segments when only a transcript and a duration are known
    (text mode). Speech is spread evenly, with a short pause at each sentence
    boundary."""
    n_sentences = max(1, n_sentences)
    duration_s = max(duration_s, 1.0)
    total_pause = min(pause_s * (n_sentences - 1), duration_s * 0.3)
    each_pause = total_pause / max(1, n_sentences - 1)
    seg_len = (duration_s - total_pause) / n_sentences
    segs, t = [], 0.0
    for _ in range(n_sentences):
        segs.append((t, t + seg_len))
        t += seg_len + each_pause
    return segs


def pacing_rubric(f: dict[str, float]) -> float:
    """0-100 pacing score from prosody features.

    The training labels come from this rubric, so the model's pacing head
    learns to reproduce it from noisy inputs. The parts are rate (60%: ideal
    130-165 WPM), pause balance (20%: speech ratio 0.70-0.90), and sentence
    rhythm (20%: pausing at sentence boundaries without being choppy). Long
    pauses (>2 s) and monotone segment lengths are penalised.
    """
    if f.get("duration_min", 0.0) <= 0:
        return 0.0
    lo, hi = IDEAL_WPM
    wpm = f["wpm"]
    rate = 100.0 - min(100.0, 1.4 * max(0.0, lo - wpm) + 1.6 * max(0.0, wpm - hi))
    sr = f["speech_ratio"]
    pause = 100.0 - min(100.0, 160.0 * max(0.0, IDEAL_SPEECH_RATIO[0] - sr) + 300.0 * max(0.0, sr - 0.92))
    pps = f["pauses_per_sentence"]
    rhythm = 100.0 - min(60.0, 40.0 * max(0.0, 0.5 - pps) + 6.0 * max(0.0, pps - 3.0))
    long_pen = min(40.0, 14.0 * f["long_pauses_per_min"])
    mono_pen = 10.0 * max(0.0, 0.25 - f["segment_cv"]) / 0.25 if f["pauses_per_min"] > 0 else 10.0
    score = 0.6 * rate + 0.2 * pause + 0.2 * rhythm - long_pen - mono_pen
    return round(min(100.0, max(0.0, score)), 2)
