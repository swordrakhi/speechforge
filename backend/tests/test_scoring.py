import pytest

from app.scoring.engine import ScoringEngine, filler_score, pacing_verdict, unsupported_claims

SPEECH = (
    "Good morning, everyone. Today I want to argue that we should ban factory farming. "
    "First, um, factory farms cause enormous suffering to animals. "
    "According to a 2019 study by Oxford University, 70 percent of farm animals live in cramped cages. "
    "Second, like, these farms pollute local rivers. "
    "In conclusion, we should ban factory farming. Thank you."
)


@pytest.fixture(scope="module")
def engine(model_dir):
    return ScoringEngine.load(model_dir, threads=1)


def test_filler_score_curve():
    assert filler_score(0) == 100
    assert filler_score(2) == pytest.approx(86.0)
    assert filler_score(5) == pytest.approx(59.0)
    assert filler_score(50) == 0


def test_pacing_verdicts():
    assert pacing_verdict(100) == "too_slow"
    assert pacing_verdict(150) == "good"
    assert pacing_verdict(200) == "too_fast"


def test_unsupported_claims_skips_elaboration():
    roles = ["thesis", "claim", "reasoning", "evidence", "claim", "reasoning", "conclusion"]
    assert unsupported_claims(roles) == [4]


def test_engine_payload(engine):
    fb = engine.score(SPEECH, segments=[(0.0, 8.0), (8.6, 20.0), (20.5, 31.0)], transcriber="mock")
    assert fb.n_words > 50
    assert 0 <= fb.overall <= 100
    assert fb.pacing.prosody["wpm"] > 0 and not fb.pacing.estimated
    assert len(fb.structure.sentences) == 7
    assert fb.transcript.startswith("Good morning")
    assert fb.tips and len(fb.tips) <= 5
    assert {"scoring", "model"} <= set(fb.latency_ms)
    for ev in fb.fillers.events:
        assert fb.transcript[ev.start : ev.end] == ev.text


def test_engine_handles_empty_and_text_mode(engine):
    empty = engine.score("   ")
    assert empty.n_words == 0 and empty.overall == 0
    assert empty.tips[0].severity == "warn"
    text_mode = engine.score(SPEECH, duration_s=30)
    assert text_mode.pacing.estimated
    assert text_mode.duration_s == 30
