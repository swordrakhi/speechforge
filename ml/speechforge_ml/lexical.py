"""Per-token lexical features fed to SpeechForgeNet alongside word embeddings.

A small Transformer trained from scratch is slow to learn "copy detection",
that is, noticing that words i..i+k are immediately repeated. Repetitions and
false starts look exactly like that ("the right the right", "it is — is"). So
we hand the model a few cheap, deterministic cues and let it learn how much to
trust each one in context:

0 in_first_copy:  the word is in the first copy of an immediately repeated 1-3 word span
1 in_second_copy: the word is in the second (kept) copy of such a span
2 dash_ahead:     a dash appears within the next 3 tokens (a false-start marker)
3 after_break:    preceded by a comma or at the start of a sentence
4 before_comma:   followed by a comma
5 filler_lexicon: the word *can* be a filler (um, like, you know, so, ...)
6 sent_initial:   first word of its sentence

The same function runs in training and at inference time.
"""

from __future__ import annotations

from collections.abc import Sequence

from .labels import DISCOURSE_FILLERS, FILLED_PAUSES
from .text import Token, sentence_ids

N_LEX = 7
_DASHES = {"—", "-"}
_FILLER_WORDS = FILLED_PAUSES | {w for phrase in DISCOURSE_FILLERS for w in phrase.split()}
MAX_REPEAT = 3


def lexical_features(tokens: Sequence[Token]) -> list[list[float]]:
    n = len(tokens)
    feats = [[0.0] * N_LEX for _ in range(n)]
    if n == 0:
        return feats
    sids = sentence_ids(tokens)
    word_idx = [i for i, t in enumerate(tokens) if t.is_word]
    words = [tokens[i].norm for i in word_idx]

    for w in range(len(words)):
        for k in range(1, MAX_REPEAT + 1):
            if w + 2 * k <= len(words) and words[w : w + k] == words[w + k : w + 2 * k]:
                same_sentence = sids[word_idx[w]] == sids[word_idx[w + 2 * k - 1]]
                if not same_sentence:
                    continue
                for j in range(k):
                    feats[word_idx[w + j]][0] = 1.0
                    feats[word_idx[w + k + j]][1] = 1.0

    for i, tok in enumerate(tokens):
        f = feats[i]
        if any(tokens[j].text in _DASHES for j in range(i + 1, min(n, i + 4))):
            f[2] = 1.0
        sent_start = i == 0 or sids[i] != sids[i - 1]
        if sent_start or tokens[i - 1].text == ",":
            f[3] = 1.0
        if i + 1 < n and tokens[i + 1].text == ",":
            f[4] = 1.0
        if tok.norm in _FILLER_WORDS:
            f[5] = 1.0
        if sent_start:
            f[6] = 1.0
    return feats
