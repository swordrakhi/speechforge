"""FastAPI application factory."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from openai import AsyncOpenAI

from . import __version__
from .config import Settings, get_settings
from .db import make_engine, make_sessionmaker
from .debate.agent import OfflineDebateAgent, OpenAIDebateAgent
from .models import Base
from .routers import auth, debates, health, live, sessions
from .scoring.engine import ScoringEngine
from .transcription.factory import Transcribers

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

        http = httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=5.0))
        openai_client = (
            AsyncOpenAI(api_key=settings.openai_api_key.get_secret_value(), base_url=settings.openai_base_url)  # type: ignore[union-attr]
            if settings.openai_enabled else None
        )
        app.state.http = http
        app.state.openai = openai_client
        app.state.transcribers = Transcribers(settings, http, openai_client)
        app.state.debate_agent = (
            OpenAIDebateAgent(openai_client, settings.openai_debate_model, settings.openai_judge_model)
            if openai_client is not None else OfflineDebateAgent()
        )
        keep_warm = asyncio.create_task(app.state.transcribers.keep_warm())

        log.info("SpeechForge %s started (env=%s, model=%s, transcriber=%s)", __version__, settings.environment,
                 app.state.scoring.model_version, settings.transcriber)
        try:
            yield
        finally:
            keep_warm.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await keep_warm
            await http.aclose()
            if openai_client is not None:
                await openai_client.close()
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
    app.include_router(live.router)
    app.include_router(debates.router)
    return app


app = create_app()
