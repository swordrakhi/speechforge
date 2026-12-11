"""Write sessions and feedback to PostgreSQL.

Live sessions call this *after* the feedback has been sent to the client, so
database latency never counts against the 2-second feedback budget.
"""

from __future__ import annotations

import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from ..models import Feedback, PracticeSession
from ..schemas import FeedbackOut

log = logging.getLogger(__name__)


def build_rows(*, session_id: uuid.UUID, user_id: uuid.UUID, mode: str, input_mode: str, topic: str | None,
               feedback: FeedbackOut) -> tuple[PracticeSession, Feedback]:
    session = PracticeSession(
        id=session_id, user_id=user_id, mode=mode, input_mode=input_mode, topic=topic,
        transcriber=feedback.transcriber, duration_s=feedback.duration_s, transcript=feedback.transcript,
    )
    details = feedback.model_dump(mode="json", exclude={"transcript", "session_id", "latency_ms"})
    fb = Feedback(
        session_id=session_id,
        overall=feedback.overall,
        pacing_score=feedback.pacing.score,
        filler_score=feedback.fillers.score,
        structure_score=feedback.structure.score,
        wpm=feedback.pacing.wpm,
        filler_count=feedback.fillers.count,
        details=details,
        latency_ms=feedback.latency_ms,
        model_version=feedback.model_version,
    )
    return session, fb


async def save_feedback(db: AsyncSession, **kwargs) -> None:
    session, fb = build_rows(**kwargs)
    db.add(session)
    await db.flush()
    db.add(fb)
    await db.commit()


async def save_feedback_background(sessionmaker: async_sessionmaker[AsyncSession], **kwargs) -> None:
    try:
        async with sessionmaker() as db:
            await save_feedback(db, **kwargs)
    except Exception:  # noqa: BLE001 - never let persistence break a live session
        log.exception("failed to persist session %s", kwargs.get("session_id"))
