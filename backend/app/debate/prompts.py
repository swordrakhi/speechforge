"""Prompts and JSON schemas for the debate agent and judge."""

from __future__ import annotations

from speechforge_ml.data.compose import stance_clause

DIFFICULTY_STYLE = {
    "easy": "Be encouraging. Make one clear counterpoint in simple language and leave the student an obvious opening.",
    "medium": "Be firm and fair. Press on the biggest gap in their case and make a solid counter-case.",
    "hard": ("Be relentless, like a championship debater. Expose every unsupported claim, anticipate their best "
             "response and pre-empt it."),
}
WORD_LIMIT = {"easy": 110, "medium": 140, "hard": 160}
ROUND_INSTRUCTION = {
    "opening": "End with one pointed question the student must answer in their next speech.",
    "rebuttal": "End with a direct challenge to the student's strongest remaining argument.",
    "closing": "This is your final speech: summarise why your side won the clash. Do not ask questions.",
}


def round_name(round_no: int, rounds: int) -> str:
    if rounds == 1:
        return "closing"
    if round_no == 1:
        return "opening"
    return "closing" if round_no == rounds else "rebuttal"


def agent_side(user_side: str) -> str:
    return "opposition" if user_side == "proposition" else "proposition"


def system_prompt(*, motion: str, user_side: str, difficulty: str, round_no: int, rounds: int) -> str:
    side = agent_side(user_side)
    stance = stance_clause(motion, 1 if side == "proposition" else -1)
    name = round_name(round_no, rounds)
    return f"""You are Forge, the AI sparring partner inside SpeechForge, a public-speaking coach. You are in a live \
mock debate with a student. Your words will be read aloud, so write the way a sharp debater speaks: short sentences, \
no markdown, no lists, no headings.

Motion: "{motion}"
You argue the {side}: {stance}. The student argues the {user_side}.
This is round {round_no} of {rounds}: your {name} speech.
Difficulty: {difficulty}. {DIFFICULTY_STYLE[difficulty]}

How to respond:
1. Call analyze_user_argument first. It returns the sentence-by-sentence structure that SpeechForge's model found \
in the student's latest speech, including claims that had no supporting evidence.
2. Rebut the student's weakest point directly. Quote or closely paraphrase it, and explain why it fails (an \
unsupported claim, a logical gap, an ignored cost or trade-off).
3. Advance one strong argument for your side, with reasoning. Never invent precise statistics, studies or quotes. \
Argue from logic, widely known facts and clearly labelled hypotheticals.
4. {ROUND_INSTRUCTION[name]}
5. Stay under {WORD_LIMIT[difficulty]} words. Be respectful: attack arguments, never the person."""


JUDGE_PROMPT = """You are an impartial, experienced debate adjudicator. You will read the full transcript of a mock \
debate between a student and an AI opponent. Judge the clash of arguments: which side engaged better with the \
other's points, supported its claims and handled rebuttals. Delivery metrics (pace, filler words) are measured \
separately, so do not judge delivery. Base the decision only on what was said. Give the student 2-3 specific strengths \
and 2-3 specific, actionable improvements, quoting their words where it helps. Scores are 0-100."""

VERDICT_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "winner": {"type": "string", "enum": ["user", "agent", "draw"]},
        "user_score": {"type": "integer", "description": "0-100"},
        "agent_score": {"type": "integer", "description": "0-100"},
        "summary": {"type": "string", "description": "2-3 sentence explanation of the decision"},
        "user_strengths": {"type": "array", "items": {"type": "string"}},
        "user_improvements": {"type": "array", "items": {"type": "string"}},
        "best_user_moment": {"type": "string"},
    },
    "required": ["winner", "user_score", "agent_score", "summary", "user_strengths", "user_improvements",
                 "best_user_moment"],
    "additionalProperties": False,
}

TOOLS: list[dict] = [
    {
        "type": "function",
        "name": "analyze_user_argument",
        "description": ("Return SpeechForge's analysis of the student's latest speech: thesis, each claim and "
                        "whether it was backed by evidence, missing structural components and delivery scores."),
        "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
        "strict": True,
    },
    {
        "type": "function",
        "name": "get_debate_state",
        "description": "Return the motion, both sides, the current round and the points you already made.",
        "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
        "strict": True,
    },
]
