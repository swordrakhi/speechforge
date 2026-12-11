"""ORM models. JSON columns are JSONB on PostgreSQL and plain JSON elsewhere (tests)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

JSONType = JSON().with_variant(JSONB(), "postgresql")


class Base(DeclarativeBase):
    type_annotation_map = {dict[str, Any]: JSONType}


def _uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(Uuid, primary_key=True, default=uuid.uuid4)


def _created() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = _uuid_pk()
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = _created()


class PracticeSession(Base):
    __tablename__ = "practice_sessions"

    id: Mapped[uuid.UUID] = _uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    mode: Mapped[str] = mapped_column(String(16), default="practice")  # practice | debate
    input_mode: Mapped[str] = mapped_column(String(16), default="audio")  # audio | text | upload
    topic: Mapped[str | None] = mapped_column(String(500))
    transcriber: Mapped[str] = mapped_column(String(64))
    duration_s: Mapped[float] = mapped_column(Float, default=0.0)
    transcript: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = _created()

    feedback: Mapped[Feedback | None] = relationship(back_populates="session", uselist=False, lazy="selectin",
                                                     cascade="all, delete-orphan")


class Feedback(Base):
    __tablename__ = "feedback"

    id: Mapped[uuid.UUID] = _uuid_pk()
    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("practice_sessions.id", ondelete="CASCADE"), unique=True, index=True
    )
    overall: Mapped[float] = mapped_column(Float)
    pacing_score: Mapped[float] = mapped_column(Float)
    filler_score: Mapped[float] = mapped_column(Float)
    structure_score: Mapped[float] = mapped_column(Float)
    wpm: Mapped[float] = mapped_column(Float)
    filler_count: Mapped[int] = mapped_column(Integer)
    details: Mapped[dict[str, Any]] = mapped_column(JSONType)
    latency_ms: Mapped[dict[str, Any]] = mapped_column(JSONType)
    model_version: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = _created()

    session: Mapped[PracticeSession] = relationship(back_populates="feedback")


class Debate(Base):
    __tablename__ = "debates"

    id: Mapped[uuid.UUID] = _uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    motion: Mapped[str] = mapped_column(Text)
    user_side: Mapped[str] = mapped_column(String(16))  # proposition | opposition
    difficulty: Mapped[str] = mapped_column(String(16))  # easy | medium | hard
    rounds: Mapped[int] = mapped_column(Integer, default=3)
    status: Mapped[str] = mapped_column(String(16), default="active")  # active | finished
    agent: Mapped[str] = mapped_column(String(80), default="")
    verdict: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)
    created_at: Mapped[datetime] = _created()
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    turns: Mapped[list[DebateTurn]] = relationship(back_populates="debate", order_by="DebateTurn.idx",
                                                   lazy="selectin", cascade="all, delete-orphan")


class DebateTurn(Base):
    __tablename__ = "debate_turns"
    __table_args__ = (UniqueConstraint("debate_id", "idx", name="uq_debate_turn_idx"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    debate_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("debates.id", ondelete="CASCADE"), index=True)
    idx: Mapped[int] = mapped_column(Integer)
    round: Mapped[int] = mapped_column(Integer)
    speaker: Mapped[str] = mapped_column(String(16))  # user | agent
    text: Mapped[str] = mapped_column(Text)
    session_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("practice_sessions.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = _created()

    debate: Mapped[Debate] = relationship(back_populates="turns")
