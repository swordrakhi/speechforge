"""Offline fallback: procedurally generated topics and arguments.

This is used when the IBM dataset cannot be downloaded (no network, CI smoke
tests). The text is far more repetitive than the real arguments, so models
trained only on this corpus are useful for smoke tests, not for production.
"""

from __future__ import annotations

import random

from .ibm import Argument, Topic

# (issue noun phrase, kind). kind="adopt": the motion is "We should adopt X";
# kind="ban": the motion is "We should ban X".
_ISSUES: list[tuple[str, str]] = [
    ("a four-day work week", "adopt"), ("universal basic income", "adopt"), ("school uniforms", "ban"),
    ("single-use plastics", "ban"), ("a sugar tax", "adopt"), ("homework in primary schools", "ban"),
    ("nuclear power", "adopt"), ("zoos", "ban"), ("compulsory voting", "adopt"),
    ("standardized testing", "ban"), ("free public transport", "adopt"), ("violent video games", "ban"),
    ("a carbon tax", "adopt"), ("animal testing", "ban"), ("year-round schooling", "adopt"),
    ("private cars in city centers", "ban"), ("a national service program", "adopt"),
    ("smartphones in classrooms", "ban"), ("lowering the voting age to sixteen", "adopt"),
    ("tobacco advertising", "ban"), ("open borders", "adopt"), ("fast fashion", "ban"),
    ("a wealth tax", "adopt"), ("facial recognition by police", "ban"), ("remote work by default", "adopt"),
    ("sports betting", "ban"), ("free college tuition", "adopt"), ("genetically modified crops", "ban"),
    ("term limits for legislators", "adopt"), ("loot boxes in games", "ban"), ("a shorter school day", "adopt"),
    ("unpaid internships", "ban"), ("rent control", "adopt"), ("cryptocurrency mining", "ban"),
    ("mandatory recycling", "adopt"), ("daylight saving time", "ban"),
]

_POSITIVE = [
    "{I} would improve the lives of {g}.",
    "{I} protects {g} from unnecessary harm.",
    "{I} is the fairest option for {g}, because it treats everyone the same.",
    "Without {i}, {g} will continue to struggle.",
    "{I} has worked well in the places that have tried it.",
    "{I} saves money in the long run, even if it costs more at first.",
    "{I} gives {g} more freedom to make their own choices.",
    "Supporting {i} sends a clear message about what we value as a society.",
    "{I} would make our communities healthier and safer.",
    "The benefits of {i} are felt most by {g}, who need them most.",
]
_NEGATIVE = [
    "{I} would hurt {g} more than it helps them.",
    "{I} costs far more than it could ever save.",
    "There is no solid evidence that {i} delivers what it promises.",
    "{I} takes away choices that {g} should be free to make.",
    "{I} creates problems that are much harder to fix later.",
    "{I} mainly benefits the wealthy while {g} pay the price.",
    "{I} has failed in many places that tried it.",
    "{I} is dangerous because it ignores the real causes of the problem.",
    "{I} puts {g} at risk for very little gain.",
    "Resources spent on {i} would do far more good elsewhere.",
]
_GROUPS = ["families", "students", "workers", "young people", "small businesses", "children", "patients",
           "older people", "local communities", "taxpayers"]


def _args(rng: random.Random, issue: str, positive: bool, n: int) -> list[Argument]:
    pool = _POSITIVE if positive else _NEGATIVE
    out = []
    for _ in range(n):
        t = rng.choice(pool).format(I=issue[0].upper() + issue[1:], i=issue, g=rng.choice(_GROUPS))
        out.append(Argument(text=t, quality=round(rng.uniform(0.35, 1.0), 3)))
    return out


def procedural_topics(seed: int = 0) -> dict[str, dict[str, Topic]]:
    rng = random.Random(seed)
    issues = list(_ISSUES)
    rng.shuffle(issues)
    cut_a, cut_b = int(len(issues) * 0.7), int(len(issues) * 0.8)
    splits = {"train": issues[:cut_a], "val": issues[cut_a:cut_b], "test": issues[cut_b:]}
    out: dict[str, dict[str, Topic]] = {}
    for split, items in splits.items():
        topics: dict[str, Topic] = {}
        for issue, kind in items:
            motion = f"We should {'adopt' if kind == 'adopt' else 'ban'} {issue}"
            pro_positive = kind == "adopt"
            topics[motion] = Topic(
                motion=motion,
                pro=_args(rng, issue, pro_positive, 30),
                con=_args(rng, issue, not pro_positive, 30),
            )
        out[split] = topics
    return out
