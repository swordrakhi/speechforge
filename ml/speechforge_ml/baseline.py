"""Rule-based filler detectors used as baselines in evaluation.

* lexicon: flags every occurrence of a known filler word or phrase, plus
  immediate word repetitions. This is how a naive "um counter" works.
* heuristic: always flags filled pauses (um/uh). Discourse fillers are
  flagged only when set off by commas or at the start of a sentence, which
  is a stronger rule-based approach.
"""

from __future__ import annotations

from collections.abc import Sequence

from .labels import FILLED_PAUSES
from .text import Token, sentence_ids

SINGLE = {"like", "so", "basically", "actually", "literally", "right", "okay", "well"}
PAIRS = {("you", "know"), ("i", "mean"), ("kind", "of"), ("sort", "of")}


def _repetitions(tokens: Sequence[Token], tags: list[int]) -> None:
    for i in range(len(tokens) - 1):
        if tokens[i].is_word and tokens[i].norm == tokens[i + 1].norm:
            tags[i] = 1


def lexicon_tags(tokens: Sequence[Token]) -> list[int]:
    tags = [0] * len(tokens)
    for i, t in enumerate(tokens):
        if t.norm in FILLED_PAUSES or t.norm in SINGLE:
            tags[i] = 1
        if i + 1 < len(tokens) and (t.norm, tokens[i + 1].norm) in PAIRS:
            tags[i] = tags[i + 1] = 1
    _repetitions(tokens, tags)
    return tags


def heuristic_tags(tokens: Sequence[Token]) -> list[int]:
    n = len(tokens)
    tags = [0] * n
    sids = sentence_ids(tokens)

    def delimited(a: int, b: int) -> bool:
        """tokens[a:b] is preceded by a comma/sentence start and followed by a comma."""
        before = a == 0 or sids[a] != sids[a - 1] or tokens[a - 1].text == ","
        after = b < n and tokens[b].text == ","
        return before and after

    for i, t in enumerate(tokens):
        if t.norm in FILLED_PAUSES:
            tags[i] = 1
        elif t.norm in SINGLE and delimited(i, i + 1):
            tags[i] = 1
        elif i + 1 < n and (t.norm, tokens[i + 1].norm) in PAIRS and delimited(i, i + 2):
            tags[i] = tags[i + 1] = 1
    _repetitions(tokens, tags)
    return tags
