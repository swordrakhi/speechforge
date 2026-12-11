from pathlib import Path

import pytest


def register(client, email="ada@example.com", password="correct horse", name="Ada"):
    return client.post("/api/auth/register", json={"email": email, "password": password, "display_name": name})


def test_register_login_me(client):
    r = register(client)
    assert r.status_code == 201, r.text
    token = r.json()["access_token"]
    assert r.json()["user"]["email"] == "ada@example.com"

    r = client.post("/api/auth/login", json={"email": "ADA@example.com", "password": "correct horse"})
    assert r.status_code == 200

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200 and me.json()["display_name"] == "Ada"


def test_duplicate_and_bad_credentials(client):
    assert register(client).status_code == 201
    assert register(client).status_code == 409
    r = client.post("/api/auth/login", json={"email": "ada@example.com", "password": "wrong password"})
    assert r.status_code == 401


def test_validation_and_missing_token(client):
    assert register(client, password="short").status_code == 422
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer nope"}).status_code == 401


def test_alembic_migration_matches_models(tmp_path, monkeypatch):
    """The hand-written migration must produce exactly the tables/columns the ORM expects."""
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine, inspect

    from app.config import get_settings
    from app.models import Base

    db = tmp_path / "migrated.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db.as_posix()}")
    get_settings.cache_clear()
    try:
        cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
        command.upgrade(cfg, "head")
    finally:
        get_settings.cache_clear()

    insp = inspect(create_engine(f"sqlite:///{db.as_posix()}"))
    for table in Base.metadata.sorted_tables:
        cols = {c["name"] for c in insp.get_columns(table.name)}
        assert cols == {c.name for c in table.columns}, table.name


@pytest.mark.parametrize("bad", ["", "x.y.z", "Bearer"])
def test_garbage_tokens_rejected(client, bad):
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {bad}"}).status_code == 401
