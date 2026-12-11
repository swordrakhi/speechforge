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


def test_upload_wav_is_transcribed_timed_and_saved(client, auth_headers):
    from app.audio.pcm import pcm_to_wav
    from tests.test_audio import synth_speech

    wav = pcm_to_wav(synth_speech([(0.5, False), (4.0, True), (0.8, False), (4.0, True), (0.5, False)]))
    r = client.post("/api/sessions/upload", files={"file": ("talk.wav", wav, "audio/wav")}, data={"topic": "transit"},
                    headers=auth_headers)
    assert r.status_code == 200, r.text
    fb = r.json()
    assert fb["transcriber"] == "mock-file" and not fb["pacing"]["estimated"]
    assert abs(fb["duration_s"] - 9.8) < 0.05
    assert {"transcription", "scoring", "total"} <= set(fb["latency_ms"])
    assert client.get("/api/sessions", headers=auth_headers).json()[0]["input_mode"] == "upload"


def test_upload_rejects_non_wav(client, auth_headers):
    r = client.post("/api/sessions/upload", files={"file": ("x.mp3", b"ID3notawav", "audio/mpeg")}, headers=auth_headers)
    assert r.status_code == 415
