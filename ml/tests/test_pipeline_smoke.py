"""End-to-end smoke test: tiny offline corpus -> train 1 epoch -> evaluate -> infer."""

import json

import pytest

from speechforge_ml import evaluate, train
from speechforge_ml.baseline import heuristic_tags, lexicon_tags
from speechforge_ml.data import build_corpus
from speechforge_ml.inference import SpeechScorer
from speechforge_ml.labels import ROLES
from speechforge_ml.text import tokenize


@pytest.fixture(scope="module")
def artifacts(tmp_path_factory):
    root = tmp_path_factory.mktemp("smoke")
    corpus, out = root / "corpus", root / "artifacts"
    assert build_corpus.main([
        "--out", str(corpus), "--stats", str(root / "STATS.md"), "--procedural",
        "--train", "96", "--val", "16", "--test", "16",
    ]) == 0
    assert train.main([
        "--corpus", str(corpus), "--out", str(out), "--epochs", "1", "--batch-size", "16",
        "--d-model", "32", "--layers", "1", "--threads", "2",
    ]) == 0
    assert evaluate.main(["--corpus", str(corpus), "--artifacts", str(out), "--latency-samples", "5"]) == 0
    return out


def test_artifacts_written(artifacts):
    for name in ("speechforge_net.pt", "vocab.json", "training_log.json", "metrics.json", "MODEL_CARD.md"):
        assert (artifacts / name).exists(), name
    metrics = json.loads((artifacts / "metrics.json").read_text())
    assert metrics["n_speeches"] == 16
    assert set(metrics["roles"]["per_class_f1"]) == set(ROLES)


def test_scorer_analysis_shape(artifacts):
    scorer = SpeechScorer(artifacts, threads=1)
    text = "Um, good morning. We should, like, ban zoos. Zoos harm animals. In conclusion, ban zoos."
    a = scorer.analyze(text, segments=[(0.0, 2.0), (2.6, 6.0), (6.5, 9.0)])
    assert a.n_words == 15 and a.n_sentences == 4
    assert len(a.sentences) == 4 and all(s.role in ROLES for s in a.sentences)
    assert 0 <= a.pacing_score <= 100 and 0 <= a.structure_score <= 100
    assert not a.pacing_estimated
    for f in a.fillers:
        assert a.text[f.start : f.end] == f.text
    assert scorer.analyze("").n_words == 0


def test_long_speech_is_chunked(artifacts):
    scorer = SpeechScorer(artifacts, threads=1)
    text = " ".join(["This is one more sentence about the motion."] * 120)  # ~1,100 tokens
    a = scorer.analyze(text, duration_s=300)
    assert a.n_sentences == 120 and len(a.sentences) == 120
    assert a.pacing_estimated


def test_baselines_tag_obvious_fillers():
    toks = tokenize("Um, I like dogs, like, a lot. The the end.")
    lex, heur = lexicon_tags(toks), heuristic_tags(toks)
    words = [t.text for t in toks]
    assert heur[words.index("Um")] == 1 and lex[words.index("Um")] == 1
    assert words[3] == "like" and words[6] == "like"
    assert lex[3] == 1 and heur[3] == 0  # "I like dogs": the naive lexicon is fooled, the heuristic is not
    assert heur[6] == 1  # ", like,"
    assert heur[words.index("The")] == 1  # repetition
