"""Transcription provider interfaces.

A live session drives a provider in four steps:
    start()  ->  append(1 s of 16 kHz PCM16) x N  ->  finish()  ->  final transcript
Providers can push interim text through `on_partial` as it arrives.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

PartialCallback = Callable[[str], Awaitable[None]]

VERBATIM_PROMPT = (
    "Verbatim transcript of a practice speech or debate. Transcribe every word exactly as spoken, "
    "including filler words and disfluencies such as um, uh, er, like, you know, I mean, repeated words "
    "and false starts. Do not clean up, summarise or rephrase."
)


class TranscriptionError(RuntimeError):
    """The provider failed. The live pipeline falls back to the file transcriber, if one is configured."""


@dataclass
class StreamContext:
    topic: str | None = None
    keywords: list[str] = field(default_factory=list)
    mock_transcript: str | None = None  # dev/test only: what the mock provider "hears"


class TranscriptionStream(ABC):
    name: str = "stream"

    def __init__(self) -> None:
        self.partial_text = ""
        self.on_partial: PartialCallback | None = None

    @abstractmethod
    async def start(self, *, language: str = "en", context: StreamContext | None = None) -> None: ...

    @abstractmethod
    async def append(self, pcm: bytes, *, boundary: bool = False) -> None:
        """Send audio. `boundary` is True when the chunk ends in silence, a safe cut point."""

    @abstractmethod
    async def finish(self, timeout: float) -> str:
        """Flush, wait for the final transcript and close."""

    async def aclose(self) -> None:  # pragma: no cover - default no-op
        return None

    async def _emit_partial(self, text: str) -> None:
        self.partial_text = text
        if self.on_partial is not None:
            await self.on_partial(text)


class FileTranscriber(ABC):
    name: str = "file"

    @abstractmethod
    async def transcribe(self, wav: bytes, *, language: str = "en", context: StreamContext | None = None) -> str: ...
