"""WS /ws/live: real-time practice sessions.

Protocol (JSON text frames unless noted):
    client -> {"type": "start", "topic": str?, "language": "en"}
    server -> {"type": "ready", "session_id", "transcriber", "sample_rate": 16000, "chunk_bytes": 32000, "max_seconds"}
    client -> <binary: 1 s of 16 kHz mono PCM16 little-endian>  (repeat)
    server -> {"type": "metrics", "elapsed", "level", "speaking", "speech_ratio", "est_wpm"}   (per chunk)
    server -> {"type": "partial", "text"}                                                        (when available)
    client -> {"type": "stop"}            (or {"type": "cancel"})
    server -> {"type": "processing"} then {"type": "feedback", "feedback": FeedbackOut}
    server -> {"type": "error", "message"} on failure
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import uuid

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from ..audio.pcm import CHUNK_BYTES, SAMPLE_RATE
from ..deps import websocket_user
from ..services.live_session import LiveSession, SessionLimitReached
from ..services.persistence import save_feedback_background
from ..transcription import TranscriptionError

router = APIRouter(tags=["live"])
log = logging.getLogger(__name__)
START_TIMEOUT_S = 30


class SocketSender:
    """Serialise sends: transcriber callbacks and the receive loop run concurrently."""

    def __init__(self, ws: WebSocket):
        self.ws = ws
        self._lock = asyncio.Lock()
        self.closed = False

    async def __call__(self, msg: dict) -> None:
        if self.closed:
            return
        async with self._lock:
            try:
                await self.ws.send_text(json.dumps(msg))
            except (WebSocketDisconnect, RuntimeError):
                self.closed = True


def spawn_background(app, coro) -> None:
    tasks: set = app.state.__dict__.setdefault("_background", set())
    task = asyncio.create_task(coro)
    tasks.add(task)
    task.add_done_callback(tasks.discard)


async def run_turn(ws: WebSocket, send: SocketSender, session: LiveSession) -> bool:
    """Receive audio until stop. Returns False if the client cancelled or disconnected."""
    while True:
        msg = await ws.receive()
        if msg["type"] == "websocket.disconnect":
            return False
        if msg.get("bytes") is not None:
            try:
                await session.add_audio(msg["bytes"])
            except SessionLimitReached as exc:
                await send({"type": "warning", "message": f"{exc} - stopping now."})
                return True
            except ValueError as exc:
                await send({"type": "error", "message": str(exc)})
                return False
        elif msg.get("text"):
            data = json.loads(msg["text"])
            if data.get("type") == "stop":
                return True
            if data.get("type") == "cancel":
                return False


@router.websocket("/ws/live")
async def live_practice(ws: WebSocket, token: str | None = Query(None)) -> None:
    user = await websocket_user(ws, token)
    if user is None:
        await ws.close(code=4401, reason="unauthorized")
        return
    await ws.accept()
    app = ws.app
    send = SocketSender(ws)
    session: LiveSession | None = None
    try:
        start = await asyncio.wait_for(ws.receive_json(), timeout=START_TIMEOUT_S)
        if start.get("type") != "start":
            await send({"type": "error", "message": "expected a start message"})
            await ws.close(code=1008)
            return
        topic = (start.get("topic") or None) and str(start["topic"])[:500]
        session = LiveSession(scoring=app.state.scoring, transcribers=app.state.transcribers,
                              settings=app.state.settings, send=send)
        try:
            await session.start(topic=topic, language=start.get("language") or "en",
                                mock_transcript=start.get("mock_transcript"))
        except TranscriptionError as exc:
            await send({"type": "error", "message": f"Transcriber unavailable: {exc}"})
            await ws.close(code=1011)
            return
        session_id = uuid.uuid4()
        await send({"type": "ready", "session_id": str(session_id), "transcriber": session.transcriber_name,
                    "sample_rate": SAMPLE_RATE, "chunk_bytes": CHUNK_BYTES,
                    "max_seconds": app.state.settings.max_session_seconds})

        if not await run_turn(ws, send, session):
            await session.abort()
            return
        await send({"type": "processing"})
        try:
            feedback = await session.finish()
        except TranscriptionError as exc:
            await send({"type": "error", "message": f"Transcription failed: {exc}"})
            await ws.close(code=1011)
            return
        feedback.session_id = session_id
        await send({"type": "feedback", "feedback": feedback.model_dump(mode="json")})
        spawn_background(app, save_feedback_background(
            app.state.sessionmaker, session_id=session_id, user_id=user.id, mode="practice", input_mode="audio",
            topic=topic, feedback=feedback,
        ))
        await ws.close()
    except (WebSocketDisconnect, TimeoutError):
        if session is not None:
            await session.abort()
    except Exception:
        log.exception("live session crashed")
        if session is not None:
            await session.abort()
        await send({"type": "error", "message": "Internal error"})
        with contextlib.suppress(RuntimeError):
            await ws.close(code=1011)
