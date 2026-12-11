"""Provider clients against local fake servers that speak the documented protocols."""

from __future__ import annotations

import base64
import io
import json
import wave
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from websockets.asyncio.server import serve

from app.audio.pcm import CHUNK_BYTES
from app.transcription import StreamContext, TranscriptionError
from app.transcription.mock import MockStream
from app.transcription.openai_rt import MIN_COMMIT_S, OpenAIRealtimeStream
from app.transcription.wispr import WisprClient, WisprStream

SILENCE_1S = b"\x00" * CHUNK_BYTES


class FakeServer:
    def __init__(self, handler):
        self.handler = handler
        self.received: list[dict] = []
        self.request = None

    async def __aenter__(self):
        async def wrapped(ws):
            self.request = ws.request
            await self.handler(self, ws)

        self._server = await serve(wrapped, "127.0.0.1", 0)
        port = self._server.sockets[0].getsockname()[1]
        self.url = f"ws://127.0.0.1:{port}/ws"
        return self

    async def __aexit__(self, *exc):
        self._server.close()
        await self._server.wait_closed()


# ---------------------------------------------------------------------- Wispr
async def wispr_happy(server: FakeServer, ws) -> None:
    async for raw in ws:
        msg = json.loads(raw)
        server.received.append(msg)
        if msg["type"] == "auth":
            await ws.send(json.dumps({"status": "auth"}))
        elif msg["type"] == "append" and msg["position"] == 1:
            await ws.send(json.dumps({"status": "text", "position": 2, "final": False, "body": {"text": "hello"}}))
        elif msg["type"] == "commit":
            await ws.send(json.dumps({"status": "info", "message": {"event": "commit_received"}}))
            await ws.send(json.dumps({"status": "text", "position": msg["total_packets"], "final": True,
                                      "body": {"text": "hello world", "detected_language": "en"}}))


async def test_wispr_stream_protocol():
    async with FakeServer(wispr_happy) as server:
        stream = WisprStream("fl-test-key", server.url)
        partials: list[str] = []

        async def on_partial(text: str) -> None:
            partials.append(text)

        stream.on_partial = on_partial
        await stream.start(language="en", context=StreamContext(keywords=["Guantanamo"]))
        await stream.append(SILENCE_1S)
        await stream.append(SILENCE_1S)
        await stream.append(SILENCE_1S[:8000], boundary=True)  # short final chunk gets padded
        assert await stream.finish(timeout=5) == "hello world"

    query = parse_qs(urlparse(server.request.path).query)
    assert query["api_key"] == ["Bearer fl-test-key"]
    auth, *appends, commit = server.received
    assert auth == {"type": "auth", "language": ["en"],
                    "context": {"app": {"name": "SpeechForge", "type": "other"}, "dictionary_context": ["Guantanamo"]}}
    assert [a["position"] for a in appends] == [0, 1, 2]
    for a in appends:
        pkt = a["audio_packets"]
        assert pkt["audio_encoding"] == "wav" and pkt["byte_encoding"] == "base64"
        assert pkt["packet_duration"] == 1.0 and len(pkt["volumes"]) == len(pkt["packets"]) == 1
        with wave.open(io.BytesIO(base64.b64decode(pkt["packets"][0]))) as w:
            assert (w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()) == (16000, 1, 2, 16000)
    assert commit == {"type": "commit", "total_packets": 3}
    assert partials == ["hello"]


async def test_wispr_auth_rejected():
    async def reject(server, ws):
        await ws.recv()
        await ws.send(json.dumps({"status": "error", "message": "invalid api key"}))

    async with FakeServer(reject) as server:
        with pytest.raises(TranscriptionError, match="rejected"):
            await WisprStream("bad", server.url).start()


async def test_wispr_error_during_stream_surfaces_on_finish():
    async def fail_on_commit(server, ws):
        async for raw in ws:
            msg = json.loads(raw)
            if msg["type"] == "auth":
                await ws.send(json.dumps({"status": "auth"}))
            elif msg["type"] == "commit":
                await ws.send(json.dumps({"status": "error", "message": "Error running inference"}))

    async with FakeServer(fail_on_commit) as server:
        stream = WisprStream("k", server.url)
        await stream.start()
        await stream.append(SILENCE_1S)
        with pytest.raises(TranscriptionError, match="inference"):
            await stream.finish(timeout=5)


async def test_wispr_rest_and_warmup():
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path.endswith("/warmup_dash"):
            return httpx.Response(200, json={"status": "warmed"})
        body = json.loads(request.content)
        assert base64.b64decode(body["audio"])[:4] == b"RIFF"
        assert body["language"] == ["en"]
        return httpx.Response(200, json={"id": "x", "text": "uploaded speech", "total_time": 420})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        client = WisprClient("fl-key", "https://wispr.test/api/v1/dash", "wss://wispr.test/api/v1/dash/ws", http)
        assert await client.warmup()
        from app.audio.pcm import pcm_to_wav

        assert await client.transcribe(pcm_to_wav(SILENCE_1S)) == "uploaded speech"
    assert all(r.headers["authorization"] == "Bearer fl-key" for r in seen)
    assert str(seen[1].url) == "https://wispr.test/api/v1/dash/api"


# --------------------------------------------------------------------- OpenAI
async def openai_happy(server: FakeServer, ws) -> None:
    n = 0
    async for raw in ws:
        msg = json.loads(raw)
        server.received.append({k: v for k, v in msg.items() if k != "audio"} | ({"audio_len": len(msg["audio"])} if "audio" in msg else {}))
        if msg["type"] == "input_audio_buffer.commit":
            n += 1
            item = f"item_{n}"
            await ws.send(json.dumps({"type": "input_audio_buffer.committed", "item_id": item}))
            await ws.send(json.dumps({"type": "conversation.item.input_audio_transcription.delta", "item_id": item,
                                      "content_index": 0, "delta": f"part {n}"}))
            await ws.send(json.dumps({"type": "conversation.item.input_audio_transcription.completed",
                                      "item_id": item, "content_index": 0, "transcript": f"Part {n}, um, done."}))


async def test_openai_realtime_protocol_and_rolling_commits():
    async with FakeServer(openai_happy) as server:
        stream = OpenAIRealtimeStream("sk-test", server.url, "gpt-live-transcribe")
        await stream.start(context=StreamContext(keywords=["cannabis", "bad<kw>"]))
        seconds = int(MIN_COMMIT_S) + 2
        for i in range(seconds):
            await stream.append(SILENCE_1S, boundary=(i == int(MIN_COMMIT_S)))  # commit once at a silent boundary
        text = await stream.finish(timeout=5)

    assert text == "Part 1, um, done. Part 2, um, done."
    assert server.request.headers["Authorization"] == "Bearer sk-test"
    session = server.received[0]
    assert session["type"] == "session.update"
    audio_in = session["session"]["audio"]["input"]
    assert session["session"]["type"] == "transcription"
    assert audio_in["format"] == {"type": "audio/pcm", "rate": 24000}
    assert audio_in["turn_detection"] is None
    assert audio_in["transcription"]["model"] == "gpt-live-transcribe"
    assert audio_in["transcription"]["keywords"] == ["cannabis"]
    assert "um" in audio_in["transcription"]["prompt"]
    appends = [m for m in server.received if m["type"] == "input_audio_buffer.append"]
    assert len(appends) == seconds
    # 1 s of 16 kHz -> 24 kHz PCM16 = 48,000 bytes -> 64,000 base64 chars
    assert appends[0]["audio_len"] == 64_000
    assert sum(m["type"] == "input_audio_buffer.commit" for m in server.received) == 2


async def test_openai_realtime_error_event():
    async def boom(server, ws):
        await ws.recv()
        await ws.send(json.dumps({"type": "error", "error": {"message": "invalid model"}}))
        await ws.wait_closed()

    async with FakeServer(boom) as server:
        stream = OpenAIRealtimeStream("sk", server.url, "nope")
        await stream.start()
        await stream.append(SILENCE_1S)
        with pytest.raises(TranscriptionError, match="invalid model"):
            await stream.finish(timeout=3)


# ----------------------------------------------------------------------- mock
async def test_mock_stream_scales_with_audio_and_uses_context():
    s = MockStream()
    await s.start()
    for _ in range(10):
        await s.append(SILENCE_1S)
    assert len((await s.finish(1)).split()) == 24
    s2 = MockStream()
    await s2.start(context=StreamContext(mock_transcript="Exactly this."))
    await s2.append(SILENCE_1S)
    assert await s2.finish(1) == "Exactly this."
