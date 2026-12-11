"""Turn the model's analysis into the feedback payload the UI shows."""

from __future__ import annotations

import time
from collections import Counter
from pathlib import Path

from speechforge_ml.features import IDEAL_WPM, Segment
from speechforge_ml.inference import Analysis, SpeechScorer

from ..schemas import FeedbackOut, FillerEventOut, FillersOut, PacingOut, SentenceOut, StructureOut
from .tips import build_tips

WEIGHTS = {"pacing": 0.3, "fillers": 0.3, "structure": 0.4}
MIN_WORDS_FOR_STRUCTURE = 25


def filler_score(per_minute: float) -> float:
    """100 at zero fillers. About 2 per minute (typical of polished speakers) scores
    ~86, and about 5 per minute (typical conversation) scores ~59."""
    if per_minute <= 1.0:
        return round(100.0 - 5.0 * per_minute, 1)
    return round(max(0.0, 95.0 - 9.0 * (per_minute - 1.0)), 1)


def pacing_verdict(wpm: float) -> str:
    lo, hi = IDEAL_WPM
    if wpm < lo - 10:
        return "too_slow"
    if wpm > hi + 5:
        return "too_fast"
    return "good"


def unsupported_claims(roles: list[str]) -> list[int]:
    """Indices of claim sentences not followed (after their own elaboration) by evidence."""
    out = []
    for i, role in enumerate(roles):
        if role != "claim":
            continue
        j = i + 1
        while j < len(roles) and roles[j] == "reasoning":
            j += 1
        if not (j < len(roles) and roles[j] == "evidence"):
            out.append(i)
    return out


class ScoringEngine:
    def __init__(self, scorer: SpeechScorer):
        self.scorer = scorer
        self.model_version = scorer.version

    @classmethod
    def load(cls, model_dir: Path, threads: int = 2) -> ScoringEngine:
        return cls(SpeechScorer(model_dir, threads=threads))

    def analyze(self, transcript: str, segments: list[Segment] | None = None,
                duration_s: float | None = None) -> Analysis:
        return self.scorer.analyze(transcript, segments=segments, duration_s=duration_s)

    def score(self, transcript: str, *, segments: list[Segment] | None = None, duration_s: float | None = None,
              transcriber: str = "text") -> FeedbackOut:
        t0 = time.perf_counter()
        a = self.analyze(transcript, segments, duration_s)
        p = a.prosody

        pacing = PacingOut(
            score=a.pacing_score,
            wpm=round(p["wpm"], 1),
            articulation_wpm=round(p["articulation_wpm"], 1),
            speech_ratio=round(p["speech_ratio"], 3),
            long_pauses=round(p["long_pauses_per_min"] * p["duration_min"]),
            verdict=pacing_verdict(p["wpm"]) if a.n_words else "good",
            estimated=a.pacing_estimated,
            prosody=p,
        )

        minutes = p["duration_min"] or (a.n_words / 150.0)
        per_minute = len(a.fillers) / minutes if minutes > 0 else 0.0
        fillers = FillersOut(
            score=filler_score(per_minute) if a.n_words else 0.0,
            count=len(a.fillers),
            per_minute=round(per_minute, 2),
            by_word=dict(Counter(f.text.lower() for f in a.fillers).most_common()),
            by_kind=dict(Counter(f.kind for f in a.fillers)),
            events=[FillerEventOut(**{k: getattr(f, k) for k in ("start", "end", "text", "kind", "confidence")})
                    for f in a.fillers],
        )

        roles = [s.role for s in a.sentences]
        unsupported = set(unsupported_claims(roles))
        missing = [part for part, ok in (
            ("thesis", "thesis" in roles),
            ("claim", "claim" in roles),
            ("evidence", "evidence" in roles),
            ("conclusion", "conclusion" in roles),
        ) if not ok]
        structure = StructureOut(
            score=a.structure_score,
            roles=dict(Counter(roles)),
            missing=missing,
            unsupported_claims=[a.sentences[i].text for i in sorted(unsupported)],
            sentences=[
                SentenceOut(start=s.start, end=s.end, text=s.text, role=s.role, confidence=s.confidence,
                            supported=(i not in unsupported) if s.role == "claim" else None)
                for i, s in enumerate(a.sentences)
            ],
        )

        overall = (WEIGHTS["pacing"] * pacing.score + WEIGHTS["fillers"] * fillers.score
                   + WEIGHTS["structure"] * structure.score)
        tips = build_tips(pacing, fillers, structure, a.n_words, MIN_WORDS_FOR_STRUCTURE)
        return FeedbackOut(
            overall=round(overall, 1),
            pacing=pacing,
            fillers=fillers,
            structure=structure,
            tips=tips,
            transcript=a.text,
            duration_s=round(duration_s if duration_s else p["duration_min"] * 60.0, 2),
            n_words=a.n_words,
            transcriber=transcriber,
            model_version=self.model_version,
            latency_ms={"scoring": round((time.perf_counter() - t0) * 1000, 2), "model": a.inference_ms},
        )
