"""Word-level vocabulary over the shared tokenizer in :mod:`speechforge_ml.text`.

The vocabulary works at the word level rather than on sub-words. Filler
labels are defined per word, so each token maps one-to-one to the words a
user sees highlighted in the UI.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable, Sequence
from pathlib import Path

from .text import Token, tokenize

PAD, UNK, NUM = "<pad>", "<unk>", "<num>"
SPECIALS = (PAD, UNK, NUM)


def token_key(text: str) -> str:
    return NUM if text[0].isdigit() else text.lower()


class Vocab:
    def __init__(self, itos: Sequence[str]):
        if tuple(itos[: len(SPECIALS)]) != SPECIALS:
            raise ValueError("vocab must start with the special tokens")
        self.itos = list(itos)
        self.stoi = {s: i for i, s in enumerate(self.itos)}

    def __len__(self) -> int:
        return len(self.itos)

    @property
    def pad_id(self) -> int:
        return 0

    @property
    def unk_id(self) -> int:
        return 1

    @classmethod
    def build(cls, texts: Iterable[str], max_size: int = 15_000, min_freq: int = 2) -> Vocab:
        counts: Counter[str] = Counter()
        for text in texts:
            counts.update(token_key(t.text) for t in tokenize(text))
        for special in SPECIALS:
            counts.pop(special, None)
        words = [w for w, c in counts.most_common() if c >= min_freq][: max_size - len(SPECIALS)]
        return cls([*SPECIALS, *words])

    def encode(self, tokens: Sequence[Token]) -> list[int]:
        return [self.stoi.get(token_key(t.text), self.unk_id) for t in tokens]

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(self.itos, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> Vocab:
        return cls(json.loads(path.read_text(encoding="utf-8")))
