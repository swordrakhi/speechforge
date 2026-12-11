"""Text normalisation, tokenisation and sentence segmentation.

Corpus generation, training and live inference all go through these functions,
so a transcript is always split into tokens and sentences the same way.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

_TOKEN_RE = re.compile(
    r"[A-Za-z]+(?:['\-][A-Za-z]+)*"  # words, contractions, hyphenated words
    r"|\d+(?:[.,]\d+)*(?:%|[A-Za-z]+)?"  # numbers, decimals, percentages, 14th, 1990s
    r"|[^\sA-Za-z\d]"  # any single punctuation / symbol character
)
_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-"})
_WS_RE = re.compile(r"\s+")

SENT_END = {".", "!", "?", "…"}
ABBREVIATIONS = {"mr", "mrs", "ms", "dr", "prof", "st", "vs", "etc", "inc", "jr", "sr", "eg", "ie", "approx"}
MAX_SENT_TOKENS = 60
NO_SPACE_BEFORE = {",", ".", "!", "?", ";", ":", "%", ")", "…"}
NO_SPACE_AFTER = {"(", "$"}


@dataclass(frozen=True, slots=True)
class Token:
    text: str
    start: int
    end: int

    @property
    def is_word(self) -> bool:
        return self.text[0].isalnum()

    @property
    def norm(self) -> str:
        return self.text.lower()


def normalize_text(text: str) -> str:
    """Normalise quotes, dashes and whitespace. Offsets returned by the
    tokenizer refer to this normalised string."""
    return _WS_RE.sub(" ", text.translate(_QUOTES)).strip()


def tokenize(text: str) -> list[Token]:
    return [Token(m.group(), m.start(), m.end()) for m in _TOKEN_RE.finditer(text)]


def sentence_ids(tokens: Sequence[Token]) -> list[int]:
    """Assign a 0-based sentence index to every token.

    A sentence ends at ., ! or ? (not after an abbreviation or a single letter
    as in "U.S."), or is force-split after MAX_SENT_TOKENS tokens, which keeps
    unpunctuated ASR output usable.
    """
    ids: list[int] = []
    sid, count, n = 0, 0, len(tokens)
    for i, tok in enumerate(tokens):
        ids.append(sid)
        count += 1
        if tok.text in SENT_END:
            if i + 1 < n and tokens[i + 1].text in SENT_END:
                continue  # "?!" or "..." -> split after the last one
            if tok.text == "." and i > 0:
                prev = tokens[i - 1].norm
                if prev in ABBREVIATIONS or (len(prev) == 1 and prev.isalpha() and prev != "i"):
                    continue
            if i + 1 < n:
                sid += 1
                count = 0
        elif count >= MAX_SENT_TOKENS and i + 1 < n:
            sid += 1
            count = 0
    return ids


@dataclass(frozen=True, slots=True)
class Sentence:
    text: str
    start: int
    end: int
    token_start: int
    token_end: int  # exclusive


def split_sentences(text: str, tokens: Sequence[Token] | None = None) -> list[Sentence]:
    toks = list(tokens) if tokens is not None else tokenize(text)
    if not toks:
        return []
    ids = sentence_ids(toks)
    out: list[Sentence] = []
    first = 0
    for i in range(1, len(toks) + 1):
        if i == len(toks) or ids[i] != ids[first]:
            s, e = toks[first].start, toks[i - 1].end
            out.append(Sentence(text[s:e], s, e, first, i))
            first = i
    return out


def detokenize(pieces: Sequence[str]) -> tuple[str, list[tuple[int, int]]]:
    """Join token strings with English spacing rules.

    Returns the text and the (start, end) character span of every piece, so
    labels attached to pieces can be carried over to the rendered string.
    """
    parts: list[str] = []
    spans: list[tuple[int, int]] = []
    pos = 0
    prev: str | None = None
    for piece in pieces:
        if prev is not None and piece not in NO_SPACE_BEFORE and prev not in NO_SPACE_AFTER:
            parts.append(" ")
            pos += 1
        spans.append((pos, pos + len(piece)))
        parts.append(piece)
        pos += len(piece)
        prev = piece
    return "".join(parts), spans


def word_count(text: str) -> int:
    return sum(1 for t in tokenize(text) if t.is_word)
