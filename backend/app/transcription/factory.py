"""Choose transcription providers from settings."""

from __future__ import annotations

import asyncio
import logging

import httpx
from openai import AsyncOpenAI

from ..config import Settings
from .base import FileTranscriber, TranscriptionError, TranscriptionStream
from .mock import MockFileTranscriber, MockStream
from .openai_rt import OpenAIFileTranscriber, OpenAIRealtimeStream
from .wispr import WisprClient

log = logging.getLogger(__name__)
KEEP_WARM_SECONDS = 240


class Transcribers:
    def __init__(self, settings: Settings, http: httpx.AsyncClient, openai_client: AsyncOpenAI | None):
        self.settings = settings
        self.openai = openai_client
        self.wispr: WisprClient | None = None
        if settings.wispr_enabled:
            self.wispr = WisprClient(settings.wispr_api_key.get_secret_value(), settings.wispr_base_url,  # type: ignore[union-attr]
                                     settings.wispr_ws_url, http)

    @property
    def primary_name(self) -> str:
        return self.settings.transcriber

    def stream(self) -> TranscriptionStream:
        kind = self.settings.transcriber
        if kind == "wispr":
            if self.wispr is None:
                raise TranscriptionError("TRANSCRIBER=wispr but WISPR_API_KEY is not configured")
            return self.wispr.stream()
        if kind == "openai":
            if self.openai is None:
                raise TranscriptionError("TRANSCRIBER=openai but OPENAI_API_KEY is not configured")
            return OpenAIRealtimeStream(self.settings.openai_api_key.get_secret_value(),  # type: ignore[union-attr]
                                        self.settings.openai_realtime_url, self.settings.openai_transcribe_model)
        return MockStream()

    def file(self) -> FileTranscriber:
        """Transcriber for uploaded recordings."""
        kind = self.settings.transcriber
        if kind == "wispr" and self.wispr is not None:
            return self.wispr
        if kind == "openai" and self.openai is not None:
            return OpenAIFileTranscriber(self.openai, self.settings.openai_file_transcribe_model)
        if kind == "mock":
            return MockFileTranscriber()
        raise TranscriptionError(f"no file transcriber available for TRANSCRIBER={kind}")

    def fallback(self) -> FileTranscriber | None:
        """Used when the live stream fails at commit: re-transcribe the buffered audio once."""
        if self.settings.transcriber_fallback == "openai" and self.openai is not None:
            return OpenAIFileTranscriber(self.openai, self.settings.openai_file_transcribe_model)
        return None

    async def keep_warm(self) -> None:
        """Background task: Wispr recommends warming the connection before you need it."""
        if self.wispr is None or self.settings.transcriber != "wispr":
            return
        while True:
            ok = await self.wispr.warmup()
            log.debug("Wispr warm-up: %s", "ok" if ok else "failed")
            await asyncio.sleep(KEEP_WARM_SECONDS)
