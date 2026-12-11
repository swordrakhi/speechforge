"""Turn corpus records into model tensors.

The corpus stores character spans. Here they are mapped back onto tokens
with the same tokenizer and sentence splitter used live, so training labels
line up with what the model sees at inference time.
"""

from __future__ import annotations

import bisect
import json
from dataclasses import dataclass
from pathlib import Path

import torch
from torch import Tensor

from .features import feature_vector
from .labels import ROLE2ID
from .lexical import N_LEX, lexical_features
from .text import sentence_ids, tokenize
from .tokenizer import Vocab

IGNORE = -100


@dataclass(slots=True)
class Encoded:
    input_ids: list[int]
    sent_ids: list[int]
    filler: list[int]
    is_word: list[bool]
    roles: list[int]
    lex: list[list[float]]
    prosody: list[float]
    pacing: float
    structure: float


def load_jsonl(path: Path, limit: int | None = None) -> list[dict]:
    out = []
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                out.append(json.loads(line))
                if limit and len(out) >= limit:
                    break
    return out


def encode_record(rec: dict, vocab: Vocab, max_len: int = 512) -> Encoded:
    toks = tokenize(rec["text"])[:max_len]
    sids = sentence_ids(toks)
    filler_starts = {s for s, _ in rec["filler_spans"]}
    unit_starts = [s for s, _, _ in rec["sentences"]]

    first_word: dict[int, int] = {}
    for i, (tok, sid) in enumerate(zip(toks, sids, strict=True)):
        if sid not in first_word or (tok.is_word and not toks[first_word[sid]].is_word):
            first_word[sid] = i
    roles = []
    for sid in range(max(sids) + 1 if sids else 0):
        unit = max(0, bisect.bisect_right(unit_starts, toks[first_word[sid]].start) - 1)
        roles.append(ROLE2ID[rec["sentences"][unit][2]])

    return Encoded(
        input_ids=vocab.encode(toks),
        sent_ids=sids,
        filler=[1 if t.start in filler_starts else 0 for t in toks],
        is_word=[t.is_word for t in toks],
        roles=roles,
        lex=lexical_features(toks),
        prosody=feature_vector(rec["prosody"]),
        pacing=float(rec["pacing"]),
        structure=float(rec["structure"]),
    )


def collate(batch: list[Encoded]) -> dict[str, Tensor]:
    B = len(batch)
    T = max(len(e.input_ids) for e in batch)
    S = max(len(e.roles) for e in batch)
    input_ids = torch.zeros(B, T, dtype=torch.long)
    sent_ids = torch.full((B, T), -1, dtype=torch.long)
    filler = torch.full((B, T), IGNORE, dtype=torch.long)
    word_mask = torch.zeros(B, T, dtype=torch.bool)
    roles = torch.full((B, S), IGNORE, dtype=torch.long)
    lex = torch.zeros(B, T, N_LEX, dtype=torch.float32)
    for i, e in enumerate(batch):
        n = len(e.input_ids)
        input_ids[i, :n] = torch.tensor(e.input_ids)
        sent_ids[i, :n] = torch.tensor(e.sent_ids)
        filler[i, :n] = torch.tensor(e.filler)
        word_mask[i, :n] = torch.tensor(e.is_word)
        roles[i, : len(e.roles)] = torch.tensor(e.roles)
        if n:
            lex[i, :n] = torch.tensor(e.lex, dtype=torch.float32)
    return {
        "input_ids": input_ids,
        "sent_ids": sent_ids,
        "filler": filler,
        "word_mask": word_mask,
        "roles": roles,
        "lex": lex,
        "prosody": torch.tensor([e.prosody for e in batch], dtype=torch.float32),
        "pacing": torch.tensor([e.pacing for e in batch], dtype=torch.float32) / 100.0,
        "structure": torch.tensor([e.structure for e in batch], dtype=torch.float32) / 100.0,
    }
