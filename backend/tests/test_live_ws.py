"""End-to-end tests of WS /ws/live using the mock transcriber."""

from __future__ import annotations

import time

import numpy as np
import pytest
from starlette.websockets import WebSocketDisconnect

from app.audio.pcm import CHUNK_BYTES
from app.transcription import TranscriptionError
from app.transcription.mock import MockFileTranscriber, MockStream
from tests.test_audio import synth_speech

SCRIPT = ("Today I will argue that we should ban targeted killing. Um, first, it, like, violates due process. "
          "According to a 2014 report by Human Rights Watch, hundreds of civilians were harmed. "
          "In conclusion, we should ban targeted killing.")


def token_of(headers: dict) -> str:
    return headers["Authorization"].split()[1]


def speak(ws, pattern) -> list[dict]:
    pcm = synth_speech(pattern)
    msgs = []
    for i in range(0, len(pcm), CHUNK_BYTES):
        ws.send_bytes(pcm[i : i + CHUNK_BYTES])
        while True:  # partial transcripts may arrive before this chunk's metrics
            m = ws.receive_json()
            msgs.append(m)
            if m["type"] == "metrics":
                break
    return msgs


def run_session(client, headers, pattern, **start) -> tuple[dict, list[dict]]:
    with client.websocket_connect(f"/ws/live?token={token_of(headers)}") as ws:
        ws.send_json({"type": "start", "topic": "Targeted killing", **start})
        ready = ws.receive_json()
        assert ready["type"] == "ready" and ready["sample_rate"] == 16000 and ready["chunk_bytes"] == CHUNK_BYTES
        metrics = [m for m in speak(ws, pattern) if m["type"] == "metrics"]
        ws.send_json({"type": "stop"})
        msgs = []
        while True:
            m = ws.receive_json()
            msgs.append(m)
            if m["type"] in ("feedback", "error"):
                break
        return msgs[-1], metrics


def wait_for_sessions(client, headers, n=1, timeout=5.0) -> list[dict]:
    deadline = time.time() + timeout
    while time.time() < deadline:
        rows = client.get("/api/sessions", headers=headers).json()
        if len(rows) >= n:
            return rows
        time.sleep(0.05)
    raise AssertionError("session was not persisted")


def test_live_session_end_to_end(client, auth_headers):
    pattern = [(0.4, False), (3.0, True), (0.7, False), (3.0, True), (0.6, False), (3.0, True), (0.3, False)]
    final, metrics = run_session(client, auth_headers, pattern, mock_transcript=SCRIPT)
    assert final["type"] == "feedback", final
    fb = final["feedback"]
    assert fb["transcript"] == SCRIPT and fb["transcriber"] == "mock"
    assert not fb["pacing"]["estimated"]
    assert abs(fb["duration_s"] - 11.0) < 0.05
    assert fb["latency_ms"]["total"] < 2000
    assert len(metrics) == 11 and metrics[-1]["elapsed"] == pytest.approx(11.0)
    assert all(0 <= m["level"] <= 1 for m in metrics)

    rows = wait_for_sessions(client, auth_headers)
    assert rows[0]["id"] == fb["session_id"] and rows[0]["input_mode"] == "audio"


def test_live_requires_token(client):
    with pytest.raises(WebSocketDisconnect) as exc, client.websocket_connect("/ws/live?token=bad") as ws:
        ws.receive_json()
    assert exc.value.code == 4401


def test_live_cancel_does_not_persist(client, auth_headers):
    with client.websocket_connect(f"/ws/live?token={token_of(auth_headers)}") as ws:
        ws.send_json({"type": "start"})
        ws.receive_json()
        speak(ws, [(2.0, True)])
        ws.send_json({"type": "cancel"})
    time.sleep(0.2)
    assert client.get("/api/sessions", headers=auth_headers).json() == []


class FailingStream(MockStream):
    name = "flaky"

    async def finish(self, timeout: float) -> str:
        raise TranscriptionError("simulated provider outage")


def test_live_falls_back_to_file_transcriber(client, auth_headers):
    transcribers = client.app.state.transcribers
    transcribers.stream = lambda: FailingStream()
    transcribers.fallback = lambda: MockFileTranscriber()
    final, _ = run_session(client, auth_headers, [(3.0, True)], mock_transcript=SCRIPT)
    assert final["type"] == "feedback"
    assert final["feedback"]["transcriber"] == "mock-file (fallback)"


def test_live_reports_error_without_fallback(client, auth_headers):
    client.app.state.transcribers.stream = lambda: FailingStream()
    final, _ = run_session(client, auth_headers, [(2.0, True)])
    assert final["type"] == "error" and "outage" in final["message"]


def test_metrics_reflect_silence_vs_speech(client, auth_headers):
    with client.websocket_connect(f"/ws/live?token={token_of(auth_headers)}") as ws:
        ws.send_json({"type": "start"})
        ws.receive_json()
        ws.send_bytes((np.zeros(16000, dtype="<i2")).tobytes())
        quiet = ws.receive_json()
        loud = speak(ws, [(1.0, True)])[-1]
        ws.send_json({"type": "cancel"})
    assert quiet["level"] < 0.05 and not quiet["speaking"]
    assert loud["level"] > 0.3 and loud["speaking"]
