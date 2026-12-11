def test_health_reports_ok(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["transcriber"] == "mock"
    assert body["debate_agent"] == "offline"


def test_settings_compose_database_url_from_parts():
    from app.config import Settings

    s = Settings(db_host="db.internal", db_user="sf", db_password="p@ss/word", db_name="speechforge", _env_file=None)
    assert s.database_url == "postgresql+asyncpg://sf:p%40ss%2Fword@db.internal:5432/speechforge"
    assert s.wispr_ws_url == "wss://platform-api.wisprflow.ai/api/v1/dash/ws"
