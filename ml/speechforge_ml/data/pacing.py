"""Simulate how a speaker would deliver a transcript in time.

A speaker profile sets the articulation rate, rate drift, how often they pause
at sentence boundaries and commas, mid-phrase hesitations, and occasional long
pauses. Walking the token sequence with that profile yields speech/silence
segments in the same format the backend's voice-activity detector produces.
"""

from __future__ import annotations

import math
import random
from dataclasses import asdict, dataclass

from ..features import Segment
from ..labels import FILLED_PAUSES


@dataclass(slots=True)
class SpeakerProfile:
    articulation_wpm: float
    drift: float  # fractional rate change from start to end of the speech
    sentence_jitter: float  # per-sentence rate variation (log-normal sigma)
    p_sentence_pause: float
    sentence_pause_mean: float
    p_comma_pause: float
    mid_pause_per_100w: float
    mid_pause_mean: float
    p_long_pause: float  # per sentence
    p_hesitation: float  # pause next to a filled pause

    def as_dict(self) -> dict:
        return asdict(self)


def sample_profile(rng: random.Random) -> SpeakerProfile:
    return SpeakerProfile(
        articulation_wpm=min(320.0, max(95.0, rng.gauss(205.0, 55.0))),
        drift=rng.uniform(-0.2, 0.25),
        sentence_jitter=rng.choice([0.02, 0.06, 0.1, 0.15, 0.25]),
        p_sentence_pause=rng.uniform(0.35, 1.0),
        sentence_pause_mean=math.exp(rng.uniform(math.log(0.3), math.log(1.5))),
        p_comma_pause=rng.uniform(0.1, 0.8),
        mid_pause_per_100w=rng.choice([0.0, 0.5, 1.5, 3.0, 6.0, 9.0]),
        mid_pause_mean=rng.uniform(0.3, 1.0),
        p_long_pause=rng.choice([0.0, 0.0, 0.02, 0.06, 0.12, 0.2]),
        p_hesitation=rng.uniform(0.2, 0.8),
    )


def _lognormal(rng: random.Random, mean: float, sigma: float = 0.35) -> float:
    return mean * math.exp(rng.gauss(-sigma * sigma / 2, sigma))


def simulate_segments(tokens: list[str], sentence_of: list[int], profile: SpeakerProfile,
                      rng: random.Random) -> list[Segment]:
    """Return speech segments (start, end) in seconds for a token sequence."""
    n_sent = (max(sentence_of) + 1) if sentence_of else 1
    sent_factor = [math.exp(rng.gauss(0.0, profile.sentence_jitter)) for _ in range(n_sent)]
    n_words = max(1, sum(1 for t in tokens if t[0].isalnum()))
    p_mid = profile.mid_pause_per_100w / 100.0

    segs: list[list[float]] = []
    t = 0.0
    seen_words = 0

    def pause(dur: float) -> None:
        nonlocal t
        t += max(0.0, dur)

    for i, tok in enumerate(tokens):
        if tok[0].isalnum():
            progress = seen_words / n_words
            rate = profile.articulation_wpm * (1.0 + profile.drift * progress) * sent_factor[sentence_of[i]]
            if tok.lower() in FILLED_PAUSES:
                if rng.random() < profile.p_hesitation:
                    pause(_lognormal(rng, 0.5))
                dur = rng.uniform(0.3, 0.85)
            else:
                length_factor = 0.6 + 0.4 * len(tok) / 4.5
                dur = (60.0 / rate) * length_factor * math.exp(rng.gauss(0.0, 0.12))
            start = t
            t += dur
            if segs and start - segs[-1][1] < 0.25:
                segs[-1][1] = t
            else:
                segs.append([start, t])
            seen_words += 1
            t += rng.uniform(0.0, 0.1)  # co-articulation gap, below the pause threshold
            if tok.lower() in FILLED_PAUSES and rng.random() < profile.p_hesitation * 0.6:
                pause(_lognormal(rng, 0.45))
            elif rng.random() < p_mid:
                pause(_lognormal(rng, profile.mid_pause_mean))
        elif tok in {".", "!", "?"}:
            if rng.random() < profile.p_long_pause:
                pause(rng.uniform(2.0, 5.0))
            elif rng.random() < profile.p_sentence_pause:
                pause(_lognormal(rng, profile.sentence_pause_mean))
        elif tok in {",", ";", ":", "—"} and rng.random() < profile.p_comma_pause:
            pause(_lognormal(rng, 0.35))
    return [(round(s, 3), round(e, 3)) for s, e in segs]
