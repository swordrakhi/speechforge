"""Mock debates: REST for setup/history, WS /ws/debate/{id} for the live rounds.

Each round: the user speaks (audio via the live pipeline, or text), receives
feedback, then the agent streams its rebuttal. After the last round the judge
returns a verdict.

    server -> {"type": "debate_state", "round", "rounds", "round_name", "next": "user"}
    client -> {"type": "start_turn", "mock_transcript"?}  then binary audio, then {"type": "stop"}
           |  {"type": "text_turn", "text": "..."}
    server -> {"type": "ready", ...} / {"type": "metrics", ...} / {"type": "partial", ...}   (audio turns)
    server -> {"type": "user_turn", "round", "feedback"}
    server -> {"type": "agent_start", "round"} {"type": "agent_tool", "name"} {"type": "agent_delta", "text"}...
    server -> {"type": "agent_done", "round", "text"}
    server -> {"type": "verdict", "verdict"}   (after the final round)
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request, WebSocket, WebSocketDisconnect, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..audio.pcm import CHUNK_BYTES, SAMPLE_RATE
from ..db import get_db
from ..debate.agent import DebateAgentError, DebateContext, TurnRecord
from ..debate.motions import MOTIONS
from ..debate.prompts import round_name
from ..deps import current_user, websocket_user
from ..models import Debate, DebateTurn, User
from ..schemas import DebateCreateIn, DebateOut, FeedbackOut
from ..services.live_session import LiveSession
from ..services.persistence import build_rows
from ..transcription import TranscriptionError
from .live import SocketSender, run_turn

router = APIRouter(tags=["debates"])
log = logging.getLogger(__name__)


@router.get("/api/debates/motions", response_model=list[str])
async def motions() -> list[str]:
    return MOTIONS


@router.post("/api/debates", response_model=DebateOut, status_code=status.HTTP_201_CREATED)
async def create_debate(body: DebateCreateIn, request: Request, user: User = Depends(current_user),
                        db: AsyncSession = Depends(get_db)) -> Debate:
    debate = Debate(user_id=user.id, motion=body.motion.strip(), user_side=body.user_side, difficulty=body.difficulty,
                    rounds=body.rounds, status="active", agent=request.app.state.debate_agent.name)
    db.add(debate)
    await db.commit()
    await db.refresh(debate, attribute_names=["turns"])
    return debate


@router.get("/api/debates", response_model=list[DebateOut])
async def list_debates(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)) -> list[Debate]:
    rows = await db.scalars(select(Debate).where(Debate.user_id == user.id).order_by(Debate.created_at.desc()).limit(50))
    return list(rows)


@router.get("/api/debates/{debate_id}", response_model=DebateOut)
async def get_debate(debate_id: uuid.UUID, user: User = Depends(current_user),
                     db: AsyncSession = Depends(get_db)) -> Debate:
    debate = await db.get(Debate, debate_id)
    if debate is None or debate.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Debate not found")
    return debate


async def _save_turn(app, debate_id: uuid.UUID, user_id: uuid.UUID, *, idx: int, round_no: int, speaker: str,
                     text: str, feedback: FeedbackOut | None, topic: str) -> None:
    async with app.state.sessionmaker() as db:
        session_id = None
        if feedback is not None:
            session_id = feedback.session_id or uuid.uuid4()
            ps, fb = build_rows(session_id=session_id, user_id=user_id, mode="debate",
                                input_mode="text" if feedback.transcriber == "text" else "audio",
                                topic=topic, feedback=feedback)
            db.add(ps)
            await db.flush()
            db.add(fb)
        db.add(DebateTurn(debate_id=debate_id, idx=idx, round=round_no, speaker=speaker, text=text,
                          session_id=session_id))
        await db.commit()


@router.websocket("/ws/debate/{debate_id}")
async def debate_socket(ws: WebSocket, debate_id: uuid.UUID, token: str | None = Query(None)) -> None:
    user = await websocket_user(ws, token)
    if user is None:
        await ws.close(code=4401, reason="unauthorized")
        return
    app = ws.app
    async with app.state.sessionmaker() as db:
        debate = await db.get(Debate, debate_id)
        if debate is None or debate.user_id != user.id:
            await ws.close(code=4404, reason="debate not found")
            return
        if debate.status != "active":
            await ws.close(code=4409, reason="debate already finished")
            return
        turns = list(debate.turns)
        ctx = DebateContext(motion=debate.motion, user_side=debate.user_side, difficulty=debate.difficulty,
                            rounds=debate.rounds)
    ctx.turns = [TurnRecord(t.speaker, t.round, t.text) for t in turns]
    # resume: the next round is one past the last round the agent answered
    ctx.round = max((t.round for t in turns if t.speaker == "agent"), default=0) + 1
    next_idx = len(turns)

    await ws.accept()
    send = SocketSender(ws)
    agent = app.state.debate_agent
    try:
        while ctx.round <= ctx.rounds:
            await send({"type": "debate_state", "round": ctx.round, "rounds": ctx.rounds,
                        "round_name": round_name(ctx.round, ctx.rounds), "next": "user"})
            msg = await ws.receive_json()
            if msg.get("type") == "text_turn":
                text = str(msg.get("text", "")).strip()
                if not text:
                    await send({"type": "error", "message": "empty speech"})
                    continue
                feedback = await asyncio.to_thread(app.state.scoring.score, text[:20_000], transcriber="text")
            elif msg.get("type") == "start_turn":
                session = LiveSession(scoring=app.state.scoring, transcribers=app.state.transcribers,
                                      settings=app.state.settings, send=send)
                try:
                    await session.start(topic=ctx.motion, mock_transcript=msg.get("mock_transcript"))
                except TranscriptionError as exc:
                    await send({"type": "error", "message": f"Transcriber unavailable: {exc}"})
                    continue
                await send({"type": "ready", "transcriber": session.transcriber_name, "sample_rate": SAMPLE_RATE,
                            "chunk_bytes": CHUNK_BYTES, "max_seconds": app.state.settings.max_session_seconds})
                if not await run_turn(ws, send, session):
                    await session.abort()
                    continue
                await send({"type": "processing"})
                try:
                    feedback = await session.finish()
                except TranscriptionError as exc:
                    await send({"type": "error", "message": f"Transcription failed: {exc}"})
                    continue
                text = feedback.transcript
                if not text.strip():
                    await send({"type": "error", "message": "We didn't catch any words - try that round again."})
                    continue
            else:
                await send({"type": "error", "message": "expected start_turn or text_turn"})
                continue

            feedback.session_id = uuid.uuid4()
            await send({"type": "user_turn", "round": ctx.round, "feedback": feedback.model_dump(mode="json")})
            ctx.turns.append(TurnRecord("user", ctx.round, feedback.transcript, feedback))
            await _save_turn(app, debate_id, user.id, idx=next_idx, round_no=ctx.round, speaker="user",
                             text=feedback.transcript, feedback=feedback, topic=ctx.motion)
            next_idx += 1

            await send({"type": "agent_start", "round": ctx.round})
            try:
                reply = await agent.rebut(ctx, send)
            except DebateAgentError as exc:
                log.warning("debate agent failed: %s", exc)
                await send({"type": "error", "message": f"Debate agent unavailable: {exc}"})
                await ws.close(code=1011)
                return
            ctx.turns.append(TurnRecord("agent", ctx.round, reply))
            await _save_turn(app, debate_id, user.id, idx=next_idx, round_no=ctx.round, speaker="agent", text=reply,
                             feedback=None, topic=ctx.motion)
            next_idx += 1
            await send({"type": "agent_done", "round": ctx.round, "text": reply})
            ctx.round += 1

        await send({"type": "judging"})
        try:
            verdict = await agent.judge(ctx)
        except DebateAgentError as exc:
            await send({"type": "error", "message": f"Judging failed: {exc}"})
            await ws.close(code=1011)
            return
        async with app.state.sessionmaker() as db:
            debate = await db.get(Debate, debate_id)
            debate.verdict = verdict
            debate.status = "finished"
            debate.finished_at = datetime.now(UTC)
            await db.commit()
        await send({"type": "verdict", "verdict": verdict})
        await ws.close()
    except WebSocketDisconnect:
        return
