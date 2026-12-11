"""FastAPI application factory."""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .config import Settings, get_settings
from .db import make_engine, make_sessionmaker
from .models import Base
from .routers import auth, health, sessions
from .scoring.engine import ScoringEngine

log = logging.getLogger("speechforge")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.settings = settings
        engine = make_engine(settings.database_url)
        app.state.db_engine = engine
        app.state.sessionmaker = make_sessionmaker(engine)
        if settings.auto_create_tables:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
        app.state.scoring = await asyncio.to_thread(ScoringEngine.load, settings.model_dir, settings.scorer_threads)
        log.info("SpeechForge %s started (env=%s, model=%s, transcriber=%s)", __version__, settings.environment,
                 app.state.scoring.model_version, settings.transcriber)
        try:
            yield
        finally:
            await engine.dispose()

    app = FastAPI(title="SpeechForge API", version=__version__, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(sessions.router)
    return app


app = create_app()
