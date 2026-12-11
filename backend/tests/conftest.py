from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "ml"))

from app.config import Settings  # noqa: E402

REAL_MODEL_DIR = ROOT / "ml" / "artifacts"
# CI sets this to a postgresql+asyncpg:// URL so the suite also runs on PostgreSQL
# (JSONB, real UUID columns, asyncpg). Locally the tests use a fresh SQLite file.
PG_URL = os.environ.get("SPEECHFORGE_TEST_DATABASE_URL")


def reset_postgres(url: str) -> None:
    """Drop every table so each test starts from an empty schema."""
    import asyncio
    import threading

    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    from app.models import Base

    async def go() -> None:
        engine = create_async_engine(url)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.execute(text("DROP TABLE IF EXISTS alembic_version"))
        await engine.dispose()

    errors: list[BaseException] = []

    def runner() -> None:
        try:
            asyncio.run(go())
        except BaseException as exc:  # noqa: BLE001 - re-raised in the caller's thread
            errors.append(exc)

    # a fresh thread, because the calling thread may already be running an event loop
    t = threading.Thread(target=runner)
    t.start()
    t.join()
    if errors:
        raise errors[0]


@pytest.fixture(scope="session")
def model_dir(tmp_path_factory) -> Path:
    """A tiny model trained in a few seconds on the offline corpus, so the API tests
    don't depend on the committed weights. Set SPEECHFORGE_TEST_MODEL_DIR to use real ones."""
    if os.environ.get("SPEECHFORGE_TEST_MODEL_DIR"):
        return Path(os.environ["SPEECHFORGE_TEST_MODEL_DIR"])
    from speechforge_ml import train
    from speechforge_ml.data import build_corpus

    root = tmp_path_factory.mktemp("model")
    build_corpus.main(["--out", str(root / "corpus"), "--stats", str(root / "stats.md"), "--procedural",
                       "--train", "64", "--val", "8", "--test", "8"])
    train.main(["--corpus", str(root / "corpus"), "--out", str(root / "artifacts"), "--epochs", "1",
                "--batch-size", "16", "--d-model", "32", "--layers", "1", "--threads", "2"])
    return root / "artifacts"


@pytest.fixture
def settings(tmp_path, model_dir) -> Settings:
    if PG_URL:
        reset_postgres(PG_URL)
    return Settings(
        environment="test",
        database_url=PG_URL or f"sqlite+aiosqlite:///{(tmp_path / 'test.db').as_posix()}",
        auto_create_tables=True,
        jwt_secret="test-secret-that-is-at-least-32-bytes-long",
        model_dir=model_dir,
        scorer_threads=1,
        transcriber="mock",
        transcriber_fallback="none",
        openai_api_key=None,
        wispr_api_key=None,
        _env_file=None,
    )


@pytest.fixture
def client(settings):
    from app.main import create_app

    with TestClient(create_app(settings)) as c:
        yield c


@pytest.fixture
def auth_headers(client):
    r = client.post("/api/auth/register",
                    json={"email": "speaker@example.com", "password": "pass-word-123", "display_name": "Speaker"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
