"""initial schema: users, practice sessions, feedback, debates

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-11
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def _created() -> sa.Column:
    return sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("display_name", sa.String(80), nullable=False),
        _created(),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "practice_sessions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("mode", sa.String(16), nullable=False),
        sa.Column("input_mode", sa.String(16), nullable=False),
        sa.Column("topic", sa.String(500), nullable=True),
        sa.Column("transcriber", sa.String(64), nullable=False),
        sa.Column("duration_s", sa.Float(), nullable=False),
        sa.Column("transcript", sa.Text(), nullable=False),
        _created(),
    )
    op.create_index("ix_practice_sessions_user_id", "practice_sessions", ["user_id"])

    op.create_table(
        "feedback",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("session_id", sa.Uuid(), sa.ForeignKey("practice_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("overall", sa.Float(), nullable=False),
        sa.Column("pacing_score", sa.Float(), nullable=False),
        sa.Column("filler_score", sa.Float(), nullable=False),
        sa.Column("structure_score", sa.Float(), nullable=False),
        sa.Column("wpm", sa.Float(), nullable=False),
        sa.Column("filler_count", sa.Integer(), nullable=False),
        sa.Column("details", JSON, nullable=False),
        sa.Column("latency_ms", JSON, nullable=False),
        sa.Column("model_version", sa.String(120), nullable=False),
        _created(),
    )
    op.create_index("ix_feedback_session_id", "feedback", ["session_id"], unique=True)

    op.create_table(
        "debates",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("motion", sa.Text(), nullable=False),
        sa.Column("user_side", sa.String(16), nullable=False),
        sa.Column("difficulty", sa.String(16), nullable=False),
        sa.Column("rounds", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("agent", sa.String(80), nullable=False),
        sa.Column("verdict", JSON, nullable=True),
        _created(),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_debates_user_id", "debates", ["user_id"])

    op.create_table(
        "debate_turns",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("debate_id", sa.Uuid(), sa.ForeignKey("debates.id", ondelete="CASCADE"), nullable=False),
        sa.Column("idx", sa.Integer(), nullable=False),
        sa.Column("round", sa.Integer(), nullable=False),
        sa.Column("speaker", sa.String(16), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("session_id", sa.Uuid(), sa.ForeignKey("practice_sessions.id", ondelete="SET NULL"), nullable=True),
        _created(),
        sa.UniqueConstraint("debate_id", "idx", name="uq_debate_turn_idx"),
    )
    op.create_index("ix_debate_turns_debate_id", "debate_turns", ["debate_id"])


def downgrade() -> None:
    op.drop_table("debate_turns")
    op.drop_table("debates")
    op.drop_table("feedback")
    op.drop_table("practice_sessions")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
