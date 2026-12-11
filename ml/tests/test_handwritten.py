import json
from pathlib import Path

import pytest

from speechforge_ml.handwritten import DEFAULT_PATH
from speechforge_ml.labels import ROLES
from speechforge_ml.text import split_sentences

SETS = sorted(DEFAULT_PATH.parent.glob("handwritten*.json"))


def test_both_sets_exist():
    assert {p.name for p in SETS} == {"handwritten.json", "handwritten_holdout.json"}


@pytest.mark.parametrize("path", SETS, ids=lambda p: p.stem)
def test_labels_are_valid_and_align_with_the_sentence_splitter(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["roles"] == list(ROLES)
    ids = [s["id"] for s in data["speeches"]]
    assert len(ids) == len(set(ids))
    for sp in data["speeches"]:
        roles = [r for r, _ in sp["sentences"]]
        assert set(roles) <= set(ROLES), sp["id"]
        text = " ".join(t for _, t in sp["sentences"])
        # evaluation pairs gold and predicted roles by position, so the counts must match
        assert len(split_sentences(text)) == len(roles), sp["id"]
