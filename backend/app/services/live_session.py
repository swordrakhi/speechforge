"""One live speaking turn: audio in, scored feedback out.

    start()  ->  add_audio(1 s PCM) ...  ->  finish()  ->  FeedbackOut

While the speaker talks, each chunk goes to the transcriber (Wispr Flow by
default) and to the VAD, and the client receives live metrics: level, elapsed
time, estimated WPM and partial text. When the speaker stops, we commit, wait
for the final transcript, and run SpeechForgeNet. The whole stop->feedback path
is timed and reported in `latency_ms`. If the live provider fails, the buffered
audio is re-transcribed once with the fallback file transcriber.
"""

from __future__ import annotations

import asyncio
import logging
import re
import time
from collections.abc import Awaitable, Callable

from ..audio.pcm import CHUNK_BYTES, SAMPLE_RATE, SAMPLE_WIDTH, duration_s, pcm_to_wav
from ..audio.vad import EnergyVAD
from ..config import Settings
from ..schemas import FeedbackOut
from ..scoring.engine import ScoringEngine
from ..transcription import StreamContext, TranscriptionError, TranscriptionStream
from ..transcription.factory import Transcribers

log = logging.getLogger(__name__)
Send = Callable[[dict], Awaitable[None]]
MAX_FRAME_BYTES = CHUNK_BYTES * 4
_STOP = {"about", "after", "should", "would", "could", "their", "there", "which", "these", "those", "being", "brings",
         "more", "than", "with", "from", "that", "this", "have", "into", "over", "good", "harm"}


class SessionLimitReached(Exception):
    pass


def topic_keywords(topic: str | None, limit: int = 12) -> list[str]:
    """Words from the topic that help the transcriber with domain vocabulary."""
    if not topic:
        return []
    words = re.findall(r"[A-Za-z][A-Za-z\-']{3,}", topic)
    seen: list[str] = []
    for w in words:
        if w.lower() not in _STOP and w.lower() not in (s.lower() for s in seen):
            seen.append(w)
    return seen[:limit]


class LiveSession:
    def __init__(self, *, scoring: ScoringEngine, transcribers: Transcribers, settings: Settings, send: Send):
        self.scoring = scoring
        self.transcribers = transcribers
        self.settings = settings
        self.send = send
        self.vad = EnergyVAD()
        self.pcm = bytearray()
        self.stream: TranscriptionStream | None = None
        self.context = StreamContext()
        self._stream_error: TranscriptionError | None = None
        self._last_metrics = 0.0

    @property
    def seconds(self) -> float:
        return len(self.pcm) / (SAMPLE_WIDTH * SAMPLE_RATE)

    @property
    def transcriber_name(self) -> str:
        return self.stream.name if self.stream else "none"

    async def start(self, *, topic: str | None = None, language: str = "en", mock_transcript: str | None = None) -> None:
        self.context = StreamContext(
            topic=topic,
            keywords=topic_keywords(topic),
            mock_transcript=mock_transcript if self.settings.transcriber == "mock" else None,
        )
        self.stream = self.transcribers.stream()
        self.stream.on_partial = self._on_partial
        await self.stream.start(language=language, context=self.context)

    async def _on_partial(self, text: str) -> None:
        await self.send({"type": "partial", "text": text})

    async def add_audio(self, pcm: bytes) -> None:
        if len(pcm) > MAX_FRAME_BYTES:
            raise ValueError(f"audio frames must be at most {MAX_FRAME_BYTES} bytes")
        pcm = pcm[: len(pcm) - len(pcm) % 2]
        if self.seconds + duration_s(pcm) > self.settings.max_session_seconds:
            raise SessionLimitReached(f"sessions are limited to {self.settings.max_session_seconds // 60} minutes")
        self.vad.feed(pcm)
        self.pcm.extend(pcm)
        if self.stream is not None and self._stream_error is None:
            try:
                await self.stream.append(pcm, boundary=self.vad.ends_in_silence())
            except TranscriptionError as exc:  # keep buffering; finish() falls back
                log.warning("live transcriber failed mid-stream: %s", exc)
                self._stream_error = exc
                await self.send({"type": "warning", "message": "Live transcription hiccup - we'll transcribe when you stop."})
        await self.send({
            "type": "metrics",
            "elapsed": round(self.seconds, 1),
            "level": round(self.vad.level, 3),
            "speaking": not self.vad.ends_in_silence(0.3),
            "speech_ratio": round(self.vad.speech_ratio(), 3),
            "est_wpm": self.vad.estimate_wpm(),
        })

    async def finish(self) -> FeedbackOut:
        t0 = time.perf_counter()
        text: str | None = None
        used = self.transcriber_name
        if self.stream is not None and self._stream_error is None:
            try:
                text = await self.stream.finish(timeout=self.settings.commit_timeout_s)
            except TranscriptionError as exc:
                log.warning("live transcriber failed at commit: %s", exc)
                self._stream_error = exc
        if text is None:
            fallback = self.transcribers.fallback()
            if fallback is None:
                raise self._stream_error or TranscriptionError("no transcript")
            text = await fallback.transcribe(pcm_to_wav(bytes(self.pcm)), context=self.context)
            used = f"{fallback.name} (fallback)"
        t1 = time.perf_counter()
        feedback = await asyncio.to_thread(
            self.scoring.score, text, segments=self.vad.segments(), duration_s=self.seconds, transcriber=used,
        )
        t2 = time.perf_counter()
        feedback.latency_ms.update(
            transcription=round((t1 - t0) * 1000, 1),
            total=round((t2 - t0) * 1000, 1),  # server-side: stop received -> feedback ready
        )
        return feedback

    async def abort(self) -> None:
        if self.stream is not None:
            await self.stream.aclose()
