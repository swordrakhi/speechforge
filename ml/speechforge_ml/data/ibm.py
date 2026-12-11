"""Loader for IBM Debater ArgQ-30k (argument quality ranking, CC-BY-3.0).

Gretz et al., "A Large-scale Dataset for Argument Quality Ranking:
Construction and Analysis", AAAI 2020. https://arxiv.org/abs/1911.11408

The dataset's own train/dev/test split is topic-disjoint, and we keep it, so
the held-out test speeches are about motions the model never saw.
"""

from __future__ import annotations

import csv
import re
import urllib.request
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from ..text import normalize_text, word_count

HF_BASE = "https://huggingface.co/datasets/ibm-research/argument_quality_ranking_30k/resolve/main"
SPLIT_FILES = {"train": "train.csv", "val": "dev.csv", "test": "test.csv"}

_JUNK_PREFIX = re.compile(r"^[^A-Za-z0-9\"']+")
_LONE_I = re.compile(r"\bi\b")
_URL = re.compile(r"https?://|www\.")


@dataclass(slots=True)
class Argument:
    text: str
    quality: float  # IBM "WA" weighted-average quality score in [0, 1]


@dataclass(slots=True)
class Topic:
    motion: str  # e.g. "We should ban whaling"
    pro: list[Argument] = field(default_factory=list)
    con: list[Argument] = field(default_factory=list)

    def side(self, stance: int) -> list[Argument]:
        return self.pro if stance > 0 else self.con


def download(raw_dir: Path, timeout: float = 60.0) -> dict[str, Path]:
    raw_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    for split, name in SPLIT_FILES.items():
        dest = raw_dir / name
        if not dest.exists() or dest.stat().st_size == 0:
            req = urllib.request.Request(f"{HF_BASE}/{name}", headers={"User-Agent": "speechforge-corpus"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                dest.write_bytes(resp.read())
        paths[split] = dest
    return paths


def clean_argument(raw: str) -> str | None:
    """Tidy a crowd-sourced argument into a speakable sentence, or None to drop it."""
    text = normalize_text(raw.replace("\\", ""))
    text = _JUNK_PREFIX.sub("", text)
    if not text or _URL.search(text):
        return None
    n_words = word_count(text)
    if n_words < 6 or n_words > 60:
        return None
    text = _LONE_I.sub("I", text)
    text = text[0].upper() + text[1:]
    if text[-1] not in ".!?":
        text = text.rstrip(",;:- ") + "."
    return text


def load_split(csv_path: Path, min_stance_conf: float = 0.6) -> dict[str, Topic]:
    topics: dict[str, Topic] = {}
    seen: dict[str, set[str]] = defaultdict(set)
    with csv_path.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            try:
                stance = int(float(row["stance_WA"]))
                conf = float(row["stance_WA_conf"])
                quality = float(row["WA"])
            except (KeyError, ValueError):
                continue
            if stance == 0 or conf < min_stance_conf:
                continue
            text = clean_argument(row["argument"])
            motion = normalize_text(row["topic"])
            if text is None or text.lower() in seen[motion]:
                continue
            seen[motion].add(text.lower())
            topic = topics.setdefault(motion, Topic(motion=motion))
            topic.side(stance).append(Argument(text=text, quality=quality))
    return {m: t for m, t in topics.items() if len(t.pro) >= 5 and len(t.con) >= 5}


def load_ibm(raw_dir: Path) -> dict[str, dict[str, Topic]]:
    """Return {"train"|"val"|"test": {motion: Topic}}; downloads on first use."""
    paths = download(raw_dir)
    return {split: load_split(path) for split, path in paths.items()}
