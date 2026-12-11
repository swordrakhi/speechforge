from speechforge_ml.data.compose import SpeechComposer, stance_clause, structure_rubric
from speechforge_ml.data.ibm import clean_argument
from speechforge_ml.data.procedural import procedural_topics
from speechforge_ml.labels import ROLES


def test_stance_clause_negates_common_motion_forms():
    assert stance_clause("We should ban whaling", 1) == "we should ban whaling"
    assert stance_clause("We should ban whaling", -1) == "we should not ban whaling"
    assert stance_clause("Homeopathy brings more harm than good", -1) == "homeopathy brings more good than harm"
    assert stance_clause("Surrogacy should be banned", -1) == "surrogacy should not be banned"


def test_clean_argument_tidies_crowd_text():
    assert clean_argument("\\ero-tolerance policies are often unfair to i think most students") == (
        "Ero-tolerance policies are often unfair to I think most students."
    )
    assert clean_argument("too short") is None
    assert clean_argument("see https://example.com for proof that this is a really bad idea") is None


def test_composer_produces_valid_roles_and_scores():
    topics = procedural_topics(seed=1)["train"]
    composer = SpeechComposer(topics, "train", seed=3)
    scores = []
    for _ in range(200):
        comp = composer.compose()
        assert comp.units
        assert all(u.role in ROLES for u in comp.units)
        assert 0.0 <= comp.structure <= 100.0
        scores.append(comp.structure)
    # the latent quality should produce a real spread of structure scores
    assert max(scores) - min(scores) > 50


def test_rubric_rewards_complete_structure():
    topics = procedural_topics(seed=2)["train"]
    composer = SpeechComposer(topics, "train", seed=5)
    comps = [composer.compose() for _ in range(400)]
    good = [c for c in comps if c.components["quality_latent"] > 0.8]
    bad = [c for c in comps if c.components["quality_latent"] < 0.2]
    mean = lambda xs: sum(x.structure for x in xs) / len(xs)  # noqa: E731
    assert mean(good) > mean(bad) + 15
    # the rubric is deterministic without noise
    c = comps[0]
    assert structure_rubric(c) == structure_rubric(c)
