from __future__ import annotations

from fastapi import APIRouter, Request
from sqlalchemy import text

from .. import __version__

router = APIRouter(tags=["health"])


@router.get("/api/health")
async def health(request: Request) -> dict:
    state = request.app.state
    settings = state.settings
    db_ok = True
    try:
        async with state.db_engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001 - report, don't crash the probe
        db_ok = False
    engine = getattr(state, "scoring", None)
    return {
        "status": "ok" if db_ok else "degraded",
        "version": __version__,
        "environment": settings.environment,
        "database": "ok" if db_ok else "unreachable",
        "model_version": engine.model_version if engine else None,
        "transcriber": settings.transcriber,
        "debate_agent": "openai" if settings.openai_enabled else "offline",
    }
