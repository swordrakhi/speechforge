"""OpenAI realtime transcription (gpt-live-transcribe) and file transcription (gpt-transcribe).

Realtime transcription sessions:
    wss://api.openai.com/v1/realtime?intent=transcription   (Authorization: Bearer <key>)
    -> session.update {type: "transcription", audio.input: {format: audio/pcm @ 24 kHz,
       transcription: {model, prompt, languages, delay}, turn_detection: null}}
    -> input_audio_buffer.append {audio: <b64 pcm16 24 kHz>}  ...  -> input_audio_buffer.commit
    <- input_audio_buffer.committed {item_id}
    <- conversation.item.input_audio_transcription.delta {item_id, delta}
    <- conversation.item.input_audio_transcription.completed {item_id, transcript}

gpt-live-transcribe has no server-side VAD, so we commit ourselves: at the first
silent boundary after at least MIN_COMMIT_S of audio. Most of the speech is
therefore already transcribed by the time the speaker presses stop, and only the
last few seconds remain when finish() runs.
"""

from __future__ import annotations

import asyncio
import base64
import contextlib
import json
import re
import time

from openai import AsyncOpenAI
from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed

from ..audio.pcm import SAMPLE_RATE, duration_s, resample
from .base import VERBATIM_PROMPT, FileTranscriber, StreamContext, TranscriptionError, TranscriptionStream

OPENAI_RATE = 24_000
MIN_COMMIT_S = 6.0
MIN_TAIL_S = 0.1
_KEYWORD_OK = re.compile(r"^[^<>\r\n]{1,60}$")


class OpenAIRealtimeStream(TranscriptionStream):
    name = "openai-realtime"

    def __init__(self, api_key: str, url: str, model: str, connect_fn=connect):
        super().__init__()
        self._api_key = api_key
        self._url = url
        self._model = model
        self._connect = connect_fn
        self._ws = None
        self._reader: asyncio.Task | None = None
        self._uncommitted_s = 0.0
        self._commits_sent = 0
        self._order: list[str] = []
        self._deltas: dict[str, str] = {}
        self._done: dict[str, str] = {}
        self._fatal: TranscriptionError | None = None
        self._changed = asyncio.Event()

    async def start(self, *, language: str = "en", context: StreamContext | None = None) -> None:
        transcription: dict = {"model": self._model, "prompt": VERBATIM_PROMPT, "languages": [language], "delay": "low"}
        if context and context.keywords:
            transcription["keywords"] = [k for k in context.keywords if _KEYWORD_OK.match(k)][:20]
        session = {
            "type": "transcription",
            "audio": {"input": {"format": {"type": "audio/pcm", "rate": OPENAI_RATE},
                                "transcription": transcription, "turn_detection": None}},
        }
        try:
            self._ws = await self._connect(self._url, additional_headers={"Authorization": f"Bearer {self._api_key}"},
                                           max_size=None, open_timeout=5, ping_interval=20)
            await self._ws.send(json.dumps({"type": "session.update", "session": session}))
        except (OSError, TimeoutError, ConnectionClosed) as exc:
            await self.aclose()
            raise TranscriptionError(f"could not connect to OpenAI realtime: {exc}") from exc
        self._reader = asyncio.create_task(self._read())

    async def append(self, pcm: bytes, *, boundary: bool = False) -> None:
        if self._ws is None:
            raise TranscriptionError("stream not started")
        if self._fatal:
            raise self._fatal
        audio = base64.b64encode(resample(pcm, SAMPLE_RATE, OPENAI_RATE)).decode("ascii")
        try:
            await self._ws.send(json.dumps({"type": "input_audio_buffer.append", "audio": audio}))
            self._uncommitted_s += duration_s(pcm)
            if boundary and self._uncommitted_s >= MIN_COMMIT_S:
                await self._commit()
        except ConnectionClosed as exc:
            raise TranscriptionError(f"OpenAI realtime connection closed: {exc}") from exc

    async def _commit(self) -> None:
        assert self._ws is not None
        await self._ws.send(json.dumps({"type": "input_audio_buffer.commit"}))
        self._commits_sent += 1
        self._uncommitted_s = 0.0

    def _joined(self) -> str:
        parts = [self._done.get(i, self._deltas.get(i, "")).strip() for i in self._order]
        return " ".join(p for p in parts if p)

    async def _read(self) -> None:
        assert self._ws is not None
        try:
            async for raw in self._ws:
                ev = json.loads(raw)
                kind = ev.get("type", "")
                item = ev.get("item_id")
                if kind == "input_audio_buffer.committed" and item:
                    self._order.append(item)
                elif kind == "conversation.item.input_audio_transcription.delta" and item:
                    self._deltas[item] = self._deltas.get(item, "") + ev.get("delta", "")
                    await self._emit_partial(self._joined())
                elif kind == "conversation.item.input_audio_transcription.completed" and item:
                    self._done[item] = ev.get("transcript", "") or ""
                    await self._emit_partial(self._joined())
                elif kind == "conversation.item.input_audio_transcription.failed" and item:
                    self._done[item] = self._deltas.get(item, "")
                elif kind == "error":
                    err = ev.get("error") or {}
                    self._fatal = TranscriptionError(f"OpenAI realtime error: {err.get('message') or err}")
                self._changed.set()
        except ConnectionClosed as exc:
            self._fatal = self._fatal or TranscriptionError(f"OpenAI realtime connection closed: {exc}")
            self._changed.set()

    def _complete(self) -> bool:
        return len(self._order) >= self._commits_sent and all(i in self._done for i in self._order)

    async def finish(self, timeout: float) -> str:
        if self._ws is None:
            raise TranscriptionError("stream not started")
        deadline = time.monotonic() + timeout
        try:
            if self._uncommitted_s >= MIN_TAIL_S:
                await self._commit()
            while not self._complete():
                if self._fatal:
                    raise self._fatal
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TranscriptionError("OpenAI final transcript timed out")
                self._changed.clear()
                with contextlib.suppress(TimeoutError):
                    await asyncio.wait_for(self._changed.wait(), timeout=remaining)
            return self._joined()
        except ConnectionClosed as exc:
            raise TranscriptionError(f"OpenAI realtime connection closed: {exc}") from exc
        finally:
            await self.aclose()

    async def aclose(self) -> None:
        if self._reader and not self._reader.done():
            self._reader.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await self._reader
        if self._ws is not None:
            with contextlib.suppress(Exception):
                await self._ws.close()
            self._ws = None


class OpenAIFileTranscriber(FileTranscriber):
    name = "openai-file"

    def __init__(self, client: AsyncOpenAI, model: str):
        self._client = client
        self._model = model

    async def transcribe(self, wav: bytes, *, language: str = "en", context: StreamContext | None = None) -> str:
        try:
            result = await self._client.audio.transcriptions.create(
                model=self._model, file=("speech.wav", wav, "audio/wav"), prompt=VERBATIM_PROMPT,
            )
        except Exception as exc:  # noqa: BLE001 - surface any SDK/HTTP error uniformly
            raise TranscriptionError(f"OpenAI file transcription failed: {exc}") from exc
        return getattr(result, "text", "") or ""
