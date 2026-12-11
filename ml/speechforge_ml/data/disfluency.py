"""Inject realistic disfluencies into token sequences and label them.

The event types are:
* filled pauses: um, uh, er, ah, hmm
* discourse fillers: like, you know, I mean, so, basically, kind of, ...
* repetitions: "the the", "I think I think"
* false starts: "we should — we must"

Every inserted token, including its attached comma or dash, is labelled 1.
The original text is labelled 0, and it contains plenty of *legitimate*
"like", "so", "right" and "kind of", which become the hard negatives the
model must learn to tell apart.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass


@dataclass(slots=True)
class Piece:
    text: str
    label: int  # 1 = disfluent
    unit: int  # index of the sentence/unit it belongs to


FILLED = [("um", 0.36), ("uh", 0.32), ("er", 0.08), ("ah", 0.08), ("hmm", 0.06), ("erm", 0.04), ("mm", 0.06)]
# (tokens, where): where = "start" | "mid" | "end"
DISCOURSE = [
    (("like",), "mid", 0.27),
    (("you", "know"), "mid", 0.17),
    (("I", "mean"), "start", 0.10),
    (("so",), "start", 0.10),
    (("basically",), "start", 0.07),
    (("kind", "of"), "mid", 0.06),
    (("sort", "of"), "mid", 0.04),
    (("actually",), "mid", 0.04),
    (("literally",), "mid", 0.03),
    (("right",), "end", 0.03),
    (("okay", "so"), "start", 0.03),
    (("well",), "start", 0.06),
]
FALSE_START_FRAGMENTS = [
    ("I", "think"), ("what", "I"), ("the", "point", "is"), ("we", "need"), ("it's",), ("they",),
    ("if", "we"), ("the",), ("there", "are"), ("my",), ("this", "is"), ("you", "can"),
]
EVENT_TYPES = [("filled", 0.45), ("discourse", 0.30), ("repetition", 0.15), ("false_start", 0.10)]

_COMMON_STARTERS = {
    "the", "we", "this", "it", "my", "our", "they", "there", "some", "but", "and", "in", "to", "that",
    "first", "second", "finally", "if", "when", "for", "a", "an", "these", "those", "many", "most",
    "people", "let", "now", "here", "what", "so", "you", "no", "not", "one", "all", "today", "thank",
    "good", "every", "without", "because", "as", "on", "with", "by", "at", "of", "from", "is", "are",
}


def _weighted(rng: random.Random, items):
    total = sum(w for *_, w in items)
    r = rng.random() * total
    for item in items:
        r -= item[-1]
        if r <= 0:
            return item
    return items[-1]


def sample_rate(rng: random.Random) -> float:
    """Fillers per 100 words: a mix of polished, average and nervous speakers."""
    r = rng.random()
    if r < 0.25:
        return rng.uniform(0.0, 1.5)
    if r < 0.70:
        return rng.uniform(1.5, 6.0)
    return rng.uniform(6.0, 14.0)


def _poisson(rng: random.Random, lam: float) -> int:
    if lam <= 0:
        return 0
    if lam > 30:
        return max(0, round(rng.gauss(lam, math.sqrt(lam))))
    k, p, limit = 0, 1.0, math.exp(-lam)
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def _decap(piece: Piece) -> None:
    t = piece.text
    if len(t) > 1 and t[0].isupper() and t[1:].islower() and t.lower() in _COMMON_STARTERS:
        piece.text = t.lower()


def _cap(text: str) -> str:
    return text[0].upper() + text[1:]


def _sentence_starts(pieces: list[Piece]) -> list[int]:
    return [i for i, p in enumerate(pieces) if i == 0 or pieces[i - 1].unit != p.unit]


def _word_positions(pieces: list[Piece]) -> list[int]:
    return [i for i, p in enumerate(pieces) if p.text[0].isalnum() and p.label == 0]


def inject(pieces: list[Piece], rng: random.Random, rate_per_100w: float) -> list[Piece]:
    """Return a new piece list with disfluency events inserted."""
    out = [Piece(p.text, p.label, p.unit) for p in pieces]
    n_words = sum(1 for p in out if p.text[0].isalnum())
    n_events = _poisson(rng, rate_per_100w * n_words / 100.0)
    for _ in range(n_events):
        kind = _weighted(rng, EVENT_TYPES)[0]
        if kind == "filled":
            _insert_filled(out, rng)
        elif kind == "discourse":
            _insert_discourse(out, rng)
        elif kind == "repetition":
            _insert_repetition(out, rng)
        else:
            _insert_false_start(out, rng)
    return out


def _insert_at(out: list[Piece], idx: int, words: list[str], unit: int, comma_after: bool, at_start: bool) -> None:
    new = [Piece(w, 1, unit) for w in words]
    if at_start:
        new[0].text = _cap(new[0].text)
        if idx < len(out):
            _decap(out[idx])
    if comma_after:
        new.append(Piece(",", 1, unit))
    out[idx:idx] = new


def _insert_filled(out: list[Piece], rng: random.Random) -> None:
    word = _weighted(rng, FILLED)[0]
    starts = set(_sentence_starts(out))
    positions = _word_positions(out)
    if not positions:
        return
    idx = rng.choice(list(starts)) if starts and rng.random() < 0.3 else rng.choice(positions)
    at_start = idx in starts
    words = [word]
    if rng.random() < 0.12:  # "um, uh"
        words = [word, ",", _weighted(rng, FILLED)[0]]
    _insert_at(out, idx, words, out[idx].unit, comma_after=rng.random() < 0.45, at_start=at_start)


def _insert_discourse(out: list[Piece], rng: random.Random) -> None:
    tokens, where, _ = _weighted(rng, DISCOURSE)
    starts = _sentence_starts(out)
    if where == "start":
        idx = rng.choice(starts)
        _insert_at(out, idx, list(tokens), out[idx].unit, comma_after=rng.random() < 0.6, at_start=True)
    elif where == "end":
        # "..., right?" -> insert before the unit's final punctuation
        ends = [i for i, p in enumerate(out) if p.text in {".", "!", "?"} and p.label == 0]
        if not ends:
            return
        i = rng.choice(ends)
        unit = out[i].unit
        out[i].text = "?"
        out[i:i] = [Piece(",", 1, unit), Piece("right", 1, unit)]
    else:
        positions = [i for i in _word_positions(out) if i not in set(starts)]
        if not positions:
            return
        idx = rng.choice(positions)
        unit = out[idx].unit
        comma = rng.random() < 0.5
        new = []
        if comma and out[idx - 1].text not in {",", "—"}:
            new.append(Piece(",", 1, unit))
        new += [Piece(t, 1, unit) for t in tokens]
        if comma:
            new.append(Piece(",", 1, unit))
        out[idx:idx] = new


def _insert_repetition(out: list[Piece], rng: random.Random) -> None:
    positions = _word_positions(out)
    if not positions:
        return
    idx = rng.choice(positions)
    k = 1 if rng.random() < 0.7 else 2
    span = [p for p in out[idx : idx + k] if p.text[0].isalnum()]
    if not span:
        return
    out[idx:idx] = [Piece(p.text, 1, p.unit) for p in span]


def _insert_false_start(out: list[Piece], rng: random.Random) -> None:
    positions = _word_positions(out)
    if not positions:
        return
    idx = rng.choice(positions)
    unit = out[idx].unit
    if rng.random() < 0.5:
        frag = [p.text for p in out[idx : idx + rng.randint(1, 3)] if p.text[0].isalnum()]
    else:
        frag = list(rng.choice(FALSE_START_FRAGMENTS))
    if not frag:
        return
    out[idx:idx] = [Piece(w, 1, unit) for w in frag] + [Piece("—", 1, unit)]


def asr_noise(pieces: list[Piece], rng: random.Random) -> list[Piece]:
    """Mimic transcript variation: some transcribers drop commas or casing."""
    out = pieces
    if rng.random() < 0.15:
        out = [p for p in out if p.text != ","]
    if rng.random() < 0.08:
        out = [Piece(p.text if p.text == "I" or p.text.startswith("I'") else p.text.lower(), p.label, p.unit) for p in out]
    return out
