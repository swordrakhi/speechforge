import random

import pytest

from speechforge_ml.data.build_corpus import build_split
from speechforge_ml.data.disfluency import Piece, inject
from speechforge_ml.data.pacing import sample_profile, simulate_segments
from speechforge_ml.data.procedural import procedural_topics
from speechforge_ml.features import (
    PROSODY_FEATURES,
    feature_vector,
    merge_segments,
    pacing_rubric,
    prosody_features,
    segments_from_text,
)
from speechforge_ml.text import sentence_ids, tokenize

SPEECH = "We should ban whaling. It is cruel, and it is like nothing else we allow. So that is my case."


def _pieces(text):
    return [Piece(t.text, 0, 0) for t in tokenize(text)]


def test_inject_only_adds_labelled_tokens():
    rng = random.Random(0)
    base = _pieces(SPEECH)
    for _ in range(50):
        out = inject(base, rng, rate_per_100w=20.0)
        kept = [p.text.lower() for p in out if p.label == 0 and p.text[0].isalnum()]
        assert kept == [p.text.lower() for p in base if p.text[0].isalnum()]
        assert any(p.label == 1 for p in out)


def test_inject_zero_rate_is_identity():
    out = inject(_pieces(SPEECH), random.Random(1), rate_per_100w=0.0)
    assert [p.text for p in out] == [t.text for t in tokenize(SPEECH)]


def test_prosody_features_known_values():
    segs = [(0.0, 10.0), (11.0, 20.0)]
    f = prosody_features(segs, n_words=50, n_sentences=2)
    assert f["duration_min"] == pytest.approx(20 / 60)
    assert f["wpm"] == pytest.approx(150.0)
    assert f["speech_ratio"] == pytest.approx(0.95)
    assert f["pauses_per_sentence"] == pytest.approx(0.5)
    assert f["mean_pause_s"] == pytest.approx(1.0)
    assert len(feature_vector(f)) == len(PROSODY_FEATURES)


def test_merge_segments_joins_short_gaps():
    assert merge_segments([(0, 1), (1.1, 2), (3, 4)]) == [(0.0, 2.0), (3.0, 4.0)]


def test_pacing_rubric_orders_speakers_sensibly():
    ideal = prosody_features(segments_from_text(300, 15, 120.0), 300, 15)  # 150 wpm
    rushed = prosody_features(segments_from_text(460, 15, 120.0), 460, 15)  # 230 wpm
    slow = prosody_features(segments_from_text(170, 15, 120.0), 170, 15)  # 85 wpm
    assert pacing_rubric(ideal) > 85
    assert pacing_rubric(ideal) > pacing_rubric(slow) > 0
    assert pacing_rubric(ideal) > pacing_rubric(rushed)


def test_simulated_segments_are_ordered_and_plausible():
    rng = random.Random(4)
    toks = tokenize(SPEECH * 5)
    sids = sentence_ids(toks)
    for _ in range(20):
        segs = simulate_segments([t.text for t in toks], sids, sample_profile(rng), rng)
        assert all(s < e for s, e in segs)
        assert all(segs[i][1] <= segs[i + 1][0] for i in range(len(segs) - 1))
        f = prosody_features(segs, sum(t.is_word for t in toks), max(sids) + 1)
        assert 40 < f["wpm"] < 330


def test_build_split_records_are_consistent():
    topics = procedural_topics(seed=0)["train"]
    recs = build_split(topics, "train", 40, seed=9, source="procedural")
    assert len(recs) == 40
    for r in recs:
        text = r["text"]
        for s, e in r["filler_spans"]:
            assert 0 <= s < e <= len(text)
        assert r["sentences"][0][0] == 0
        assert 0 <= r["pacing"] <= 100 and 0 <= r["structure"] <= 100
        assert set(r["prosody"]) == set(PROSODY_FEATURES)
