"""Deterministic offline transcriber for local development and tests.

It doesn't recognise speech. It "hears" either the transcript supplied in the
stream context or a built-in sample speech, trimmed to roughly the amount of
audio received (about 2.4 words per second).
"""

from __future__ import annotations

from ..audio.pcm import duration_s
from .base import FileTranscriber, StreamContext, TranscriptionStream

SAMPLE_SPEECH = (
    "Good morning, everyone. Today I want to argue that, um, we should make public transport free. "
    "First, free transit cuts traffic and pollution in our cities. "
    "For example, in Luxembourg, ridership rose sharply after fares were removed in 2020. "
    "Second, it is, like, a matter of fairness, because low-income families spend the largest share of "
    "their income on getting to work. "
    "Some people argue that it costs too much, but the costs of congestion are far higher. "
    "In conclusion, free public transport is good for the planet and good for people. Thank you."
)
WORDS_PER_SECOND = 2.4


def _take(script: str, seconds: float) -> str:
    words = script.split()
    n = max(8, int(seconds * WORDS_PER_SECOND))
    return " ".join(words[:n])


class MockStream(TranscriptionStream):
    name = "mock"

    def __init__(self) -> None:
        super().__init__()
        self._script = SAMPLE_SPEECH
        self._exact = False
        self._seconds = 0.0

    async def start(self, *, language: str = "en", context: StreamContext | None = None) -> None:
        if context and context.mock_transcript:
            self._script, self._exact = context.mock_transcript, True

    async def append(self, pcm: bytes, *, boundary: bool = False) -> None:
        before = self._seconds
        self._seconds += duration_s(pcm)
        if int(self._seconds) // 5 > int(before) // 5:
            await self._emit_partial(_take(self._script, self._seconds))

    async def finish(self, timeout: float) -> str:
        return self._script if self._exact else _take(self._script, self._seconds)


class MockFileTranscriber(FileTranscriber):
    name = "mock-file"

    async def transcribe(self, wav: bytes, *, language: str = "en", context: StreamContext | None = None) -> str:
        if context and context.mock_transcript:
            return context.mock_transcript
        seconds = max(0.0, (len(wav) - 44) / 32_000)
        return _take(SAMPLE_SPEECH, seconds)
