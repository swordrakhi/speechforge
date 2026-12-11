"""Debate agents.

OpenAIDebateAgent is a tool-using agent loop on the OpenAI Responses API:
  1. Stream a response with the debate tools available. The first step forces
     `analyze_user_argument`, so every rebuttal is grounded in what the student
     actually said, as parsed by SpeechForgeNet.
  2. Run the requested tools locally and send `function_call_output` items back.
  3. Stream the final rebuttal text to the client delta by delta.
At the end of the debate a structured-output call (JSON schema) produces the verdict.

OfflineDebateAgent is a deterministic, template-based sparring partner. It is
used when no OpenAI key is configured, so the whole debate flow still works
offline (and in tests).
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from statistics import fmean
from typing import Any, Protocol

from speechforge_ml.data.compose import lower_first, stance_clause

from ..schemas import FeedbackOut
from .prompts import (
    JUDGE_PROMPT,
    TOOLS,
    VERDICT_SCHEMA,
    agent_side,
    round_name,
    system_prompt,
)

log = logging.getLogger(__name__)
Emit = Callable[[dict], Awaitable[None]]
MAX_AGENT_STEPS = 4


class DebateAgentError(RuntimeError):
    pass


@dataclass
class TurnRecord:
    speaker: str  # user | agent
    round: int
    text: str
    feedback: FeedbackOut | None = None


@dataclass
class DebateContext:
    motion: str
    user_side: str
    difficulty: str
    rounds: int
    round: int = 1
    turns: list[TurnRecord] = field(default_factory=list)

    @property
    def agent_side(self) -> str:
        return agent_side(self.user_side)

    @property
    def round_name(self) -> str:
        return round_name(self.round, self.rounds)

    def latest_user_turn(self) -> TurnRecord | None:
        return next((t for t in reversed(self.turns) if t.speaker == "user"), None)


# ------------------------------------------------------------------- tools
def analyze_user_argument(ctx: DebateContext) -> dict:
    turn = ctx.latest_user_turn()
    if turn is None:
        return {"available": False, "reason": "the student has not spoken yet"}
    fb = turn.feedback
    if fb is None:
        return {"available": True, "transcript": turn.text, "note": "no model analysis stored for this turn"}
    sents = fb.structure.sentences
    return {
        "available": True,
        "thesis": next((s.text for s in sents if s.role == "thesis"), None),
        "claims": [{"text": s.text, "supported_by_evidence": bool(s.supported)} for s in sents if s.role == "claim"],
        "evidence": [s.text for s in sents if s.role == "evidence"],
        "rebuttals": [s.text for s in sents if s.role == "rebuttal"],
        "missing_components": fb.structure.missing,
        "structure_score": fb.structure.score,
        "delivery": {"wpm": fb.pacing.wpm, "filler_words": fb.fillers.count, "pacing_score": fb.pacing.score},
    }


def get_debate_state(ctx: DebateContext) -> dict:
    return {
        "motion": ctx.motion,
        "your_side": ctx.agent_side,
        "student_side": ctx.user_side,
        "round": ctx.round,
        "round_name": ctx.round_name,
        "rounds_total": ctx.rounds,
        "your_previous_speeches": [t.text for t in ctx.turns if t.speaker == "agent"],
    }


TOOL_IMPLS: dict[str, Callable[[DebateContext], dict]] = {
    "analyze_user_argument": analyze_user_argument,
    "get_debate_state": get_debate_state,
}


def run_tool(name: str, arguments: str | None, ctx: DebateContext) -> dict:
    impl = TOOL_IMPLS.get(name)
    if impl is None:
        return {"error": f"unknown tool {name}"}
    return impl(ctx)


def render_debate(ctx: DebateContext, *, for_judge: bool = False) -> str:
    lines = [f'Motion: "{ctx.motion}"', ""]
    for t in ctx.turns:
        who = (f"Student ({ctx.user_side})" if t.speaker == "user"
               else (f"AI opponent ({ctx.agent_side})" if for_judge else f"You ({ctx.agent_side})"))
        lines.append(f"[Round {t.round}] {who}: {t.text}")
    if not for_judge:
        lines += ["", f"Deliver your {ctx.round_name} speech for round {ctx.round} now."]
    return "\n".join(lines)


def delivery_summary(ctx: DebateContext) -> dict:
    fbs = [t.feedback for t in ctx.turns if t.speaker == "user" and t.feedback is not None]
    if not fbs:
        return {}
    return {
        "overall": round(fmean(f.overall for f in fbs), 1),
        "pacing": round(fmean(f.pacing.score for f in fbs), 1),
        "fillers": round(fmean(f.fillers.score for f in fbs), 1),
        "structure": round(fmean(f.structure.score for f in fbs), 1),
        "filler_words": sum(f.fillers.count for f in fbs),
    }


class DebateAgent(Protocol):
    name: str

    async def rebut(self, ctx: DebateContext, emit: Emit) -> str: ...

    async def judge(self, ctx: DebateContext) -> dict: ...


def _item_dict(item: Any) -> dict:
    if hasattr(item, "model_dump"):
        return item.model_dump(exclude_none=True)
    return dict(item) if isinstance(item, dict) else dict(vars(item))


# ------------------------------------------------------------------ OpenAI
class OpenAIDebateAgent:
    def __init__(self, client: Any, model: str, judge_model: str):
        self.client = client
        self.model = model
        self.judge_model = judge_model
        self.name = f"openai:{model}"

    async def rebut(self, ctx: DebateContext, emit: Emit) -> str:
        instructions = system_prompt(motion=ctx.motion, user_side=ctx.user_side, difficulty=ctx.difficulty,
                                     round_no=ctx.round, rounds=ctx.rounds)
        items: list[dict] = [{"role": "user", "content": render_debate(ctx)}]
        for step in range(MAX_AGENT_STEPS):
            forced = step == 0 and ctx.latest_user_turn() is not None
            try:
                stream = await self.client.responses.create(
                    model=self.model,
                    instructions=instructions,
                    input=items,
                    tools=TOOLS,
                    tool_choice={"type": "function", "name": "analyze_user_argument"} if forced else "auto",
                    stream=True,
                    max_output_tokens=800,
                )
                text: list[str] = []
                outputs: list[Any] = []
                async for event in stream:
                    kind = getattr(event, "type", "")
                    if kind == "response.output_text.delta":
                        text.append(event.delta)
                        await emit({"type": "agent_delta", "text": event.delta})
                    elif kind == "response.output_item.done":
                        outputs.append(event.item)
                    elif kind in ("response.failed", "error"):
                        raise DebateAgentError(f"OpenAI response failed: {getattr(event, 'message', '') or kind}")
            except DebateAgentError:
                raise
            except Exception as exc:  # noqa: BLE001 - SDK/network errors
                raise DebateAgentError(f"OpenAI request failed: {exc}") from exc

            calls = [o for o in outputs if getattr(o, "type", None) == "function_call"]
            if not calls:
                answer = "".join(text).strip()
                if answer:
                    return answer
                raise DebateAgentError("the model returned an empty rebuttal")
            items += [_item_dict(o) for o in outputs]
            for call in calls:
                await emit({"type": "agent_tool", "name": call.name})
                result = run_tool(call.name, getattr(call, "arguments", None), ctx)
                items.append({"type": "function_call_output", "call_id": call.call_id, "output": json.dumps(result)})
        raise DebateAgentError("the agent did not finish within the step limit")

    async def judge(self, ctx: DebateContext) -> dict:
        try:
            resp = await self.client.responses.create(
                model=self.judge_model,
                instructions=JUDGE_PROMPT,
                input=render_debate(ctx, for_judge=True),
                text={"format": {"type": "json_schema", "name": "debate_verdict", "schema": VERDICT_SCHEMA,
                                 "strict": True}},
                max_output_tokens=900,
            )
            verdict = json.loads(resp.output_text)
        except Exception as exc:  # noqa: BLE001
            raise DebateAgentError(f"judging failed: {exc}") from exc
        verdict["delivery"] = delivery_summary(ctx)
        verdict["judge"] = self.name
        return verdict


# ----------------------------------------------------------------- offline
_FILLED = re.compile(r"\b(?:um+|uh+|erm|er|ah|hmm+)\b,?\s*", re.IGNORECASE)
_SIGNPOST = re.compile(
    r"^(?:(?:first(?:ly)?|second(?:ly)?|third(?:ly)?|also|and|so|next|finally|moreover|furthermore|"
    r"in addition|my (?:first|second|third|final) (?:point|reason) is(?: that)?)\b,?\s*)+",
    re.IGNORECASE,
)


def clean_quote(text: str) -> str:
    """Make a user's sentence quotable: drop filled pauses and leading signposts."""
    text = _FILLED.sub("", text)
    text = _SIGNPOST.sub("", text.strip())
    return re.sub(r"\s{2,}", " ", text).strip().rstrip(".!? ")


def best_moment(ctx: DebateContext) -> str:
    """The user's first evidence sentence, else their thesis, else their first sentence."""
    for role in ("evidence", "thesis"):
        for t in ctx.turns:
            if t.speaker == "user" and t.feedback:
                for s in t.feedback.structure.sentences:
                    if s.role == role:
                        return s.text
    first = next((t.text for t in ctx.turns if t.speaker == "user"), "")
    return re.split(r"(?<=[.!?])\s+", first.strip(), maxsplit=1)[0][:300]


class OfflineDebateAgent:
    """Template rebuttals grounded in the model's analysis. No network required."""

    name = "offline-sparring-partner"

    def __init__(self, delay_s: float = 0.02):
        self.delay_s = delay_s

    def compose(self, ctx: DebateContext) -> str:
        analysis = analyze_user_argument(ctx)
        stance = stance_clause(ctx.motion, 1 if ctx.agent_side == "proposition" else -1)
        claims = analysis.get("claims") or []
        weak = next((c["text"] for c in claims if not c["supported_by_evidence"]), None)
        target = weak or (claims[0]["text"] if claims else None)
        parts = []
        if target:
            quoted = lower_first(clean_quote(target))
            if weak:
                parts.append(f"You told us that {quoted}. But you never backed that up with evidence, "
                             "and an assertion is not an argument.")
            else:
                parts.append(f"You argued that {quoted}. Even if that is true, it ignores the costs on the other side.")
        else:
            parts.append("I didn't hear a clear claim from you, so let me give the audience one.")
        parts.append(f"My side's position is simple: {stance}. Every policy has trade-offs, and the people who bear "
                     "those costs deserve to be heard before we change the rules for everyone.")
        if "thesis" in analysis.get("missing_components", []):
            parts.append("I'm also still waiting for you to tell us exactly what you are arguing for.")
        name = ctx.round_name
        if name == "closing":
            parts.append("The clash today came down to evidence, and on that, my side delivered and yours did not.")
        elif name == "opening":
            parts.append("So here is my question: what evidence would change your mind?")
        else:
            parts.append("Answer this directly: who pays the price if you are wrong?")
        return " ".join(parts)

    async def rebut(self, ctx: DebateContext, emit: Emit) -> str:
        await emit({"type": "agent_tool", "name": "analyze_user_argument"})
        text = self.compose(ctx)
        for word in text.split(" "):
            await emit({"type": "agent_delta", "text": word + " "})
            if self.delay_s:
                await asyncio.sleep(self.delay_s)
        return text

    async def judge(self, ctx: DebateContext) -> dict:
        delivery = delivery_summary(ctx)
        user = round(delivery.get("structure", 50.0) * 0.6 + delivery.get("overall", 50.0) * 0.4)
        agent = 70
        unsupported = [c for t in ctx.turns if t.speaker == "user" and t.feedback
                       for c in t.feedback.structure.unsupported_claims]
        return {
            "winner": "user" if user > agent + 3 else ("agent" if user < agent - 3 else "draw"),
            "user_score": user,
            "agent_score": agent,
            "summary": "Offline judge: the decision is based on SpeechForgeNet's structure and delivery scores.",
            "user_strengths": ["You completed every round of the debate."]
            + (["Your arguments were well organised."] if delivery.get("structure", 0) >= 70 else []),
            "user_improvements": ([f"Back up claims like: \"{clean_quote(unsupported[0])}.\""] if unsupported else [])
            + ["Answer your opponent's question directly before moving on."],
            "best_user_moment": best_moment(ctx),
            "delivery": delivery,
            "judge": self.name,
        }
