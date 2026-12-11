"""Debate agent loop (fake OpenAI client) and the /ws/debate flow end to end."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from app.debate.agent import (
    DebateAgentError,
    DebateContext,
    OfflineDebateAgent,
    OpenAIDebateAgent,
    TurnRecord,
)
from app.debate.prompts import round_name, system_prompt
from tests.test_live_ws import SCRIPT, speak, token_of


# ------------------------------------------------------------- fake OpenAI
class FakeItem(SimpleNamespace):
    def model_dump(self, exclude_none: bool = True) -> dict:
        return {k: v for k, v in vars(self).items() if v is not None or not exclude_none}


class FakeStream:
    def __init__(self, events):
        self._events = list(events)

    def __aiter__(self):
        return self

    async def __anext__(self):
        if not self._events:
            raise StopAsyncIteration
        return self._events.pop(0)


def ev(type_, **kw):
    return SimpleNamespace(type=type_, **kw)


class FakeResponses:
    def __init__(self, script):
        self.script = list(script)
        self.calls: list[dict] = []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        step = self.script.pop(0)
        if isinstance(step, Exception):
            raise step
        if kwargs.get("stream"):
            return FakeStream(step)
        return SimpleNamespace(output_text=step)


class FakeOpenAI:
    def __init__(self, script):
        self.responses = FakeResponses(script)


def tool_call_step(name="analyze_user_argument", call_id="call_1"):
    item = FakeItem(type="function_call", id="fc_1", call_id=call_id, name=name, arguments="{}")
    return [ev("response.output_item.added", item=item), ev("response.output_item.done", item=item)]


def text_step(words):
    msg = FakeItem(type="message", id="msg_1", role="assistant", content=[{"type": "output_text", "text": "".join(words)}])
    return [ev("response.output_text.delta", delta=w) for w in words] + [ev("response.output_item.done", item=msg)]


VERDICT = {"winner": "user", "user_score": 78, "agent_score": 71, "summary": "Close.", "user_strengths": ["a"],
           "user_improvements": ["b"], "best_user_moment": "c"}


def ctx_with_user_turn(engine) -> DebateContext:
    ctx = DebateContext(motion="We should ban targeted killing", user_side="proposition", difficulty="hard", rounds=2)
    ctx.turns.append(TurnRecord("user", 1, SCRIPT, engine.score(SCRIPT, duration_s=30)))
    return ctx


@pytest.fixture(scope="module")
def engine(model_dir):
    from app.scoring.engine import ScoringEngine

    return ScoringEngine.load(model_dir, threads=1)


# ---------------------------------------------------------------- unit tests
def test_prompt_mentions_sides_and_round():
    p = system_prompt(motion="We should ban zoos", user_side="proposition", difficulty="easy", round_no=1, rounds=3)
    assert "opposition: we should not ban zoos" in p and "round 1 of 3" in p and "analyze_user_argument" in p
    assert [round_name(i, 3) for i in (1, 2, 3)] == ["opening", "rebuttal", "closing"]
    assert round_name(1, 1) == "closing"


async def test_openai_agent_tool_loop_and_streaming(engine):
    fake = FakeOpenAI([tool_call_step(), text_step(["You claim ", "due process ", "matters. Prove it."]),
                       json.dumps(VERDICT)])
    agent = OpenAIDebateAgent(fake, "gpt-6.2-sol", "gpt-6.2-sol")
    ctx = ctx_with_user_turn(engine)
    emitted: list[dict] = []

    async def emit(msg):
        emitted.append(msg)

    text = await agent.rebut(ctx, emit)
    assert text == "You claim due process matters. Prove it."
    first, second = fake.responses.calls[:2]
    assert first["tool_choice"] == {"type": "function", "name": "analyze_user_argument"}
    assert first["stream"] is True and first["model"] == "gpt-6.2-sol"
    assert {t["name"] for t in first["tools"]} == {"analyze_user_argument", "get_debate_state"}
    assert all(t["strict"] and t["parameters"]["additionalProperties"] is False for t in first["tools"])
    assert second["tool_choice"] == "auto"
    out = next(i for i in second["input"] if i.get("type") == "function_call_output")
    assert out["call_id"] == "call_1"
    analysis = json.loads(out["output"])
    assert analysis["available"] and "claims" in analysis and "missing_components" in analysis
    assert any(i.get("type") == "function_call" for i in second["input"])  # the call item is echoed back
    assert [m["type"] for m in emitted] == ["agent_tool", "agent_delta", "agent_delta", "agent_delta"]

    verdict = await agent.judge(ctx)
    assert verdict["winner"] == "user" and verdict["delivery"]["overall"] >= 0
    fmt = fake.responses.calls[2]["text"]["format"]
    assert fmt["type"] == "json_schema" and fmt["strict"] is True


async def test_openai_agent_errors_are_wrapped(engine):
    agent = OpenAIDebateAgent(FakeOpenAI([RuntimeError("429 rate limited")]), "m", "m")

    async def emit(_):
        return None

    with pytest.raises(DebateAgentError, match="rate limited"):
        await agent.rebut(ctx_with_user_turn(engine), emit)


async def test_offline_agent_targets_unsupported_claim(engine):
    ctx = DebateContext(motion="We should ban zoos", user_side="proposition", difficulty="medium", rounds=3)
    fb = engine.score("We should ban zoos. Zoos are cruel to animals. In conclusion, ban zoos.", duration_s=10)
    ctx.turns.append(TurnRecord("user", 1, fb.transcript, fb))
    text = OfflineDebateAgent(delay_s=0).compose(ctx)
    assert "we should not ban zoos" in text
    assert text.endswith("?")  # opening round ends with a question


# --------------------------------------------------------------- end to end
def run_debate(client, headers, debate_id, turns):
    events: list[dict] = []
    with client.websocket_connect(f"/ws/debate/{debate_id}?token={token_of(headers)}") as ws:
        for turn in turns:
            state = ws.receive_json()
            assert state["type"] == "debate_state"
            events.append(state)
            if turn == "audio":
                ws.send_json({"type": "start_turn", "mock_transcript": SCRIPT})
                assert ws.receive_json()["type"] == "ready"
                speak(ws, [(3.0, True)])
                ws.send_json({"type": "stop"})
            else:
                ws.send_json({"type": "text_turn", "text": turn})
            while True:
                m = ws.receive_json()
                events.append(m)
                if m["type"] in ("agent_done", "error"):
                    break
        while True:
            m = ws.receive_json()
            events.append(m)
            if m["type"] in ("verdict", "error"):
                break
    return events


def test_debate_end_to_end_offline_agent(client, auth_headers):
    assert "We should ban zoos" in client.get("/api/debates/motions").json()
    r = client.post("/api/debates", json={"motion": "We should ban zoos", "user_side": "proposition",
                                          "difficulty": "easy", "rounds": 2}, headers=auth_headers)
    assert r.status_code == 201, r.text
    debate = r.json()
    assert debate["agent"] == "offline-sparring-partner" and debate["status"] == "active"

    events = run_debate(client, auth_headers, debate["id"], [
        "Today I argue that we should ban zoos. Zoos, um, confine animals in tiny spaces.",
        "audio",
    ])
    kinds = [e["type"] for e in events]
    assert kinds.count("user_turn") == 2 and kinds.count("agent_done") == 2
    assert "agent_delta" in kinds and kinds[-1] == "verdict"
    assert events[-1]["verdict"]["judge"] == "offline-sparring-partner"
    user_turns = [e for e in events if e["type"] == "user_turn"]
    assert user_turns[1]["feedback"]["transcript"] == SCRIPT

    saved = client.get(f"/api/debates/{debate['id']}", headers=auth_headers).json()
    assert saved["status"] == "finished" and saved["verdict"]["user_score"] >= 0
    assert [t["speaker"] for t in saved["turns"]] == ["user", "agent", "user", "agent"]
    assert [t["round"] for t in saved["turns"]] == [1, 1, 2, 2]
    debate_sessions = client.get("/api/sessions?mode=debate", headers=auth_headers).json()
    assert len(debate_sessions) == 2

    # a finished debate can't be reopened
    from starlette.websockets import WebSocketDisconnect

    with pytest.raises(WebSocketDisconnect) as exc, \
            client.websocket_connect(f"/ws/debate/{debate['id']}?token={token_of(auth_headers)}") as ws:
        ws.receive_json()
    assert exc.value.code == 4409


def test_debate_with_openai_agent_injected(client, auth_headers):
    client.app.state.debate_agent = OpenAIDebateAgent(
        FakeOpenAI([tool_call_step(), text_step(["Rebuttal ", "one."]), json.dumps(VERDICT)]), "fake-model", "fake-model")
    debate = client.post("/api/debates", json={"motion": "We should ban targeted killing", "rounds": 1},
                         headers=auth_headers).json()
    events = run_debate(client, auth_headers, debate["id"], ["Targeted killing violates due process."])
    assert any(e["type"] == "agent_tool" and e["name"] == "analyze_user_argument" for e in events)
    assert next(e for e in events if e["type"] == "agent_done")["text"] == "Rebuttal one."
    assert events[-1]["verdict"]["winner"] == "user"


def test_debate_access_control(client, auth_headers):
    debate = client.post("/api/debates", json={"motion": "We should ban zoos"}, headers=auth_headers).json()
    other = client.post("/api/auth/register", json={"email": "x@example.com", "password": "password-x",
                                                    "display_name": "X"}).json()["access_token"]
    assert client.get(f"/api/debates/{debate['id']}", headers={"Authorization": f"Bearer {other}"}).status_code == 404
    from starlette.websockets import WebSocketDisconnect

    with pytest.raises(WebSocketDisconnect) as exc, client.websocket_connect(f"/ws/debate/{debate['id']}?token={other}") as ws:
        ws.receive_json()
    assert exc.value.code == 4404


def test_clean_quote_strips_fillers_and_signposts():
    from app.debate.agent import clean_quote

    assert clean_quote("First, um, it cuts traffic, uh, a lot.") == "it cuts traffic, a lot"
    assert clean_quote("Second, and also it helps families.") == "it helps families"
    assert clean_quote("My second reason is that zoos are cruel!") == "zoos are cruel"
