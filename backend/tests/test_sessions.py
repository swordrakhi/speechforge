TRANSCRIPT = (
    "Today I will argue that we should legalize cannabis. Um, prohibition has failed. "
    "For example, in Canada, adults reported feeling safer after legalization. In conclusion, legalize it."
)


def test_score_text_saves_and_lists(client, auth_headers):
    r = client.post("/api/score", json={"transcript": TRANSCRIPT, "duration_s": 20, "topic": "cannabis"},
                    headers=auth_headers)
    assert r.status_code == 200, r.text
    fb = r.json()
    assert fb["session_id"] and fb["transcriber"] == "text"
    assert set(fb) >= {"overall", "pacing", "fillers", "structure", "tips", "latency_ms"}

    lst = client.get("/api/sessions", headers=auth_headers).json()
    assert len(lst) == 1 and lst[0]["id"] == fb["session_id"]
    assert lst[0]["overall"] == fb["overall"] and lst[0]["input_mode"] == "text"

    detail = client.get(f"/api/sessions/{fb['session_id']}", headers=auth_headers).json()
    assert detail["transcript"] == fb["transcript"]
    assert detail["feedback"]["structure"]["sentences"]

    assert client.delete(f"/api/sessions/{fb['session_id']}", headers=auth_headers).status_code == 204
    assert client.get("/api/sessions", headers=auth_headers).json() == []


def test_score_without_saving(client, auth_headers):
    r = client.post("/api/score", json={"transcript": TRANSCRIPT, "save": False}, headers=auth_headers)
    assert r.status_code == 200 and r.json()["session_id"] is None
    assert client.get("/api/sessions", headers=auth_headers).json() == []


def test_sessions_are_private(client, auth_headers):
    sid = client.post("/api/score", json={"transcript": TRANSCRIPT}, headers=auth_headers).json()["session_id"]
    other = client.post("/api/auth/register", json={"email": "other@example.com", "password": "another-pass",
                                                    "display_name": "Other"}).json()["access_token"]
    h2 = {"Authorization": f"Bearer {other}"}
    assert client.get(f"/api/sessions/{sid}", headers=h2).status_code == 404
    assert client.delete(f"/api/sessions/{sid}", headers=h2).status_code == 404
    assert client.get("/api/sessions", headers=h2).json() == []


def test_score_requires_auth(client):
    assert client.post("/api/score", json={"transcript": TRANSCRIPT}).status_code == 401
