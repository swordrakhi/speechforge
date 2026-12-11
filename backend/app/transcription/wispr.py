"""Wispr Flow API client (https://api-docs.wisprflow.ai).

The streaming protocol, as documented:
    wss://platform-api.wisprflow.ai/api/v1/dash/ws?api_key=Bearer%20<KEY>
    -> {"type": "auth", "language": ["en"], "context": {...}}       <- {"status": "auth"}
    -> {"type": "append", "position": n, "audio_packets": {packets: [b64 wav], volumes: [..],
        packet_duration: 1.0, audio_encoding: "wav", byte_encoding: "base64"}}
    -> {"type": "commit", "total_packets": N}                        <- {"status": "text", "final": true,
                                                                          "body": {"text": ...}}
REST: POST /api with {"audio": <b64 16 kHz wav>, "language": [...], "context": {...}} (max 6 min).
Warm-up: GET /warmup_dash keeps a hot path to Wispr's servers and lowers first-request latency.

NOTE: Wispr's docs contradict themselves on the append message shape (`audio` vs `audio_packets`).
This client follows the documented code sample. Verify it against a live key: tests/test_transcription.py
pins the exact messages sent.
"""

from __future__ import annotations

import asyncio
import base64
import contextlib
import json
import logging
from urllib.parse import quote

import httpx
from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed

from ..audio.pcm import CHUNK_BYTES, duration_s, pcm_to_wav, rms
from .base import FileTranscriber, StreamContext, TranscriptionError, TranscriptionStream

log = logging.getLogger(__name__)


def wispr_context(ctx: StreamContext | None) -> dict:
    context: dict = {"app": {"name": "SpeechForge", "type": "other"}}
    if ctx and ctx.keywords:
        context["dictionary_context"] = [k for k in ctx.keywords if k][:50]
    return context


class WisprStream(TranscriptionStream):
    name = "wispr"

    def __init__(self, api_key: str, ws_url: str, connect_fn=connect):
        super().__init__()
        self._api_key = api_key
        self._ws_url = ws_url
        self._connect = connect_fn
        self._ws = None
        self._reader: asyncio.Task | None = None
        self._final: asyncio.Future[str] | None = None
        self._position = 0

    async def start(self, *, language: str = "en", context: StreamContext | None = None) -> None:
        url = f"{self._ws_url}?api_key={quote('Bearer ' + self._api_key, safe='')}"
        try:
            self._ws = await self._connect(url, max_size=None, open_timeout=5, ping_interval=20)
            await self._ws.send(json.dumps({"type": "auth", "language": [language], "context": wispr_context(context)}))
            reply = json.loads(await asyncio.wait_for(self._ws.recv(), timeout=5))
        except (OSError, TimeoutError, ConnectionClosed) as exc:
            await self.aclose()
            raise TranscriptionError(f"could not connect to Wispr Flow: {exc}") from exc
        if reply.get("status") != "auth":
            await self.aclose()
            raise TranscriptionError(f"Wispr Flow rejected the session: {reply.get('message') or reply}")
        self._final = asyncio.get_running_loop().create_future()
        self._reader = asyncio.create_task(self._read())

    async def append(self, pcm: bytes, *, boundary: bool = False) -> None:
        if self._ws is None or self._final is None:
            raise TranscriptionError("stream not started")
        if self._final.done() and self._final.exception():
            raise self._final.exception()  # type: ignore[misc]
        if len(pcm) < CHUNK_BYTES:  # Wispr wants equal-duration packets: pad the last one with silence
            pcm = pcm + b"\x00" * (CHUNK_BYTES - len(pcm))
        packet = base64.b64encode(pcm_to_wav(pcm)).decode("ascii")
        msg = {
            "type": "append",
            "position": self._position,
            "audio_packets": {
                "packets": [packet],
                "volumes": [round(rms(pcm), 4)],
                "packet_duration": duration_s(pcm),
                "audio_encoding": "wav",
                "byte_encoding": "base64",
            },
        }
        try:
            await self._ws.send(json.dumps(msg))
        except ConnectionClosed as exc:
            raise TranscriptionError(f"Wispr connection closed: {exc}") from exc
        self._position += 1

    async def _read(self) -> None:
        assert self._ws is not None and self._final is not None
        try:
            async for raw in self._ws:
                msg = json.loads(raw)
                status = msg.get("status")
                if status == "text":
                    text = (msg.get("body") or {}).get("text", "") or ""
                    if msg.get("final"):
                        if not self._final.done():
                            self._final.set_result(text)
                        return
                    await self._emit_partial(text)
                elif status == "error":
                    if not self._final.done():
                        self._final.set_exception(TranscriptionError(f"Wispr error: {msg.get('message') or msg}"))
                    return
        except ConnectionClosed as exc:
            if not self._final.done():
                self._final.set_exception(TranscriptionError(f"Wispr connection closed: {exc}"))
        except Exception as exc:  # noqa: BLE001
            if not self._final.done():
                self._final.set_exception(TranscriptionError(f"Wispr stream failed: {exc}"))

    async def finish(self, timeout: float) -> str:
        if self._ws is None or self._final is None:
            raise TranscriptionError("stream not started")
        try:
            if not self._final.done():
                await self._ws.send(json.dumps({"type": "commit", "total_packets": self._position}))
            return await asyncio.wait_for(asyncio.shield(self._final), timeout=timeout)
        except TimeoutError as exc:
            raise TranscriptionError("Wispr final transcript timed out") from exc
        except ConnectionClosed as exc:
            raise TranscriptionError(f"Wispr connection closed: {exc}") from exc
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


class WisprClient(FileTranscriber):
    """REST transcription + warm-up, and a factory for streams."""

    name = "wispr-rest"

    def __init__(self, api_key: str, base_url: str, ws_url: str, http: httpx.AsyncClient, connect_fn=connect):
        self._api_key = api_key
        self._base = base_url.rstrip("/")
        self._ws_url = ws_url
        self._http = http
        self._connect = connect_fn

    @property
    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._api_key}"}

    def stream(self) -> WisprStream:
        return WisprStream(self._api_key, self._ws_url, self._connect)

    async def warmup(self) -> bool:
        try:
            r = await self._http.get(f"{self._base}/warmup_dash", headers=self._headers, timeout=5)
            return r.status_code == 200
        except httpx.HTTPError as exc:
            log.warning("Wispr warm-up failed: %s", exc)
            return False

    async def transcribe(self, wav: bytes, *, language: str = "en", context: StreamContext | None = None) -> str:
        body = {"audio": base64.b64encode(wav).decode("ascii"), "language": [language], "context": wispr_context(context)}
        try:
            r = await self._http.post(f"{self._base}/api", json=body, headers=self._headers, timeout=60)
        except httpx.HTTPError as exc:
            raise TranscriptionError(f"Wispr REST request failed: {exc}") from exc
        if r.status_code != 200:
            raise TranscriptionError(f"Wispr REST error {r.status_code}: {r.text[:200]}")
        return r.json().get("text", "")
