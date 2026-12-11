from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from ..db import get_db
from ..deps import current_user
from ..models import PracticeSession, User
from ..schemas import FeedbackOut, ScoreTextIn, SessionDetail, SessionSummary
from ..services.persistence import save_feedback

router = APIRouter(prefix="/api", tags=["sessions"])


def _summary(s: PracticeSession) -> dict:
    fb = s.feedback
    return {
        "id": s.id, "mode": s.mode, "input_mode": s.input_mode, "topic": s.topic, "created_at": s.created_at,
        "duration_s": s.duration_s,
        "overall": fb.overall if fb else None,
        "pacing_score": fb.pacing_score if fb else None,
        "filler_score": fb.filler_score if fb else None,
        "structure_score": fb.structure_score if fb else None,
        "wpm": fb.wpm if fb else None,
        "filler_count": fb.filler_count if fb else None,
    }


@router.post("/score", response_model=FeedbackOut)
async def score_text(body: ScoreTextIn, request: Request, user: User = Depends(current_user),
                     db: AsyncSession = Depends(get_db)) -> FeedbackOut:
    """Score a typed or pasted transcript ("text mode", useful without a microphone)."""
    engine = request.app.state.scoring
    feedback = await run_in_threadpool(engine.score, body.transcript, duration_s=body.duration_s, transcriber="text")
    if body.save:
        feedback.session_id = uuid.uuid4()
        await save_feedback(db, session_id=feedback.session_id, user_id=user.id, mode="practice",
                            input_mode="text", topic=body.topic, feedback=feedback)
    return feedback


@router.get("/sessions", response_model=list[SessionSummary])
async def list_sessions(limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
                        mode: str | None = Query(None, pattern="^(practice|debate)$"),
                        user: User = Depends(current_user), db: AsyncSession = Depends(get_db)) -> list[dict]:
    q = select(PracticeSession).where(PracticeSession.user_id == user.id)
    if mode:
        q = q.where(PracticeSession.mode == mode)
    rows = await db.scalars(q.order_by(PracticeSession.created_at.desc()).limit(limit).offset(offset))
    return [_summary(s) for s in rows]


async def _owned(db: AsyncSession, session_id: uuid.UUID, user: User) -> PracticeSession:
    s = await db.get(PracticeSession, session_id)
    if s is None or s.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Session not found")
    return s


@router.get("/sessions/{session_id}", response_model=SessionDetail)
async def get_session(session_id: uuid.UUID, user: User = Depends(current_user),
                      db: AsyncSession = Depends(get_db)) -> dict:
    s = await _owned(db, session_id, user)
    fb = s.feedback
    feedback = None
    if fb:
        feedback = {**fb.details, "overall": fb.overall, "latency_ms": fb.latency_ms, "session_id": str(s.id),
                    "transcript": s.transcript}
    return {**_summary(s), "transcript": s.transcript, "transcriber": s.transcriber, "feedback": feedback}


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(session_id: uuid.UUID, user: User = Depends(current_user),
                         db: AsyncSession = Depends(get_db)) -> Response:
    s = await _owned(db, session_id, user)
    await db.delete(s)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
