"""Pydantic request/response models (the frontend mirrors these in src/api/types.ts)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --------------------------------------------------------------------- auth
class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=80)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(ORM):
    id: uuid.UUID
    email: str
    display_name: str
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: UserOut


# ----------------------------------------------------------------- feedback
class FillerEventOut(BaseModel):
    start: int
    end: int
    text: str
    kind: str
    confidence: float


class SentenceOut(BaseModel):
    start: int
    end: int
    text: str
    role: str
    confidence: float
    supported: bool | None = None  # claims: followed by evidence?


class PacingOut(BaseModel):
    score: float
    wpm: float
    articulation_wpm: float
    speech_ratio: float
    long_pauses: int
    verdict: Literal["too_slow", "good", "too_fast"]
    estimated: bool
    prosody: dict[str, float]


class FillersOut(BaseModel):
    score: float
    count: int
    per_minute: float
    by_word: dict[str, int]
    by_kind: dict[str, int]
    events: list[FillerEventOut]


class StructureOut(BaseModel):
    score: float
    roles: dict[str, int]
    missing: list[str]
    unsupported_claims: list[str]
    sentences: list[SentenceOut]


class Tip(BaseModel):
    area: Literal["pacing", "fillers", "structure", "overall"]
    severity: Literal["praise", "info", "warn"]
    message: str


class FeedbackOut(BaseModel):
    session_id: uuid.UUID | None = None
    overall: float
    pacing: PacingOut
    fillers: FillersOut
    structure: StructureOut
    tips: list[Tip]
    transcript: str
    duration_s: float
    n_words: int
    transcriber: str
    model_version: str
    latency_ms: dict[str, float]


class ScoreTextIn(BaseModel):
    transcript: str = Field(min_length=1, max_length=50_000)
    duration_s: float | None = Field(default=None, gt=0, le=3600)
    topic: str | None = Field(default=None, max_length=500)
    save: bool = True


class SessionSummary(BaseModel):
    id: uuid.UUID
    mode: str
    input_mode: str
    topic: str | None
    created_at: datetime
    duration_s: float
    overall: float | None
    pacing_score: float | None
    filler_score: float | None
    structure_score: float | None
    wpm: float | None
    filler_count: int | None


class SessionDetail(SessionSummary):
    transcript: str
    transcriber: str
    feedback: dict[str, Any] | None


# ------------------------------------------------------------------- debate
class DebateCreateIn(BaseModel):
    motion: str = Field(min_length=5, max_length=500)
    user_side: Literal["proposition", "opposition"] = "proposition"
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    rounds: int = Field(default=3, ge=1, le=3)


class DebateTurnOut(ORM):
    idx: int
    round: int
    speaker: str
    text: str
    session_id: uuid.UUID | None
    created_at: datetime


class DebateOut(ORM):
    id: uuid.UUID
    motion: str
    user_side: str
    difficulty: str
    rounds: int
    status: str
    agent: str
    verdict: dict[str, Any] | None
    created_at: datetime
    finished_at: datetime | None
    turns: list[DebateTurnOut] = []
