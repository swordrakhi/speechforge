from speechforge_ml.lexical import N_LEX, lexical_features
from speechforge_ml.text import tokenize


def feats(text):
    toks = tokenize(text)
    return toks, lexical_features(toks)


def test_repetition_spans_mark_first_and_second_copy():
    toks, f = feats("It is the right the right type. Fine fine.")
    words = [t.text for t in toks]
    first = [words[i] for i, x in enumerate(f) if x[0]]
    second = [words[i] for i, x in enumerate(f) if x[1]]
    assert first == ["the", "right", "Fine"]
    assert second == ["the", "right", "fine"]
    assert all(len(x) == N_LEX for x in f)


def test_repetition_does_not_cross_sentences_and_skips_dash():
    toks, f = feats("We agree. We agree with it is — is an honor.")
    words = [t.text for t in toks]
    assert not any(x[0] for x in f[: words.index("with")])  # "We agree. We agree" spans a boundary
    i = words.index("is")
    assert f[i][0] == 1.0 and f[i][2] == 1.0  # first "is": repeated, dash ahead


def test_comma_and_lexicon_cues():
    toks, f = feats("So, it was, like, huge.")
    words = [t.text for t in toks]
    like = words.index("like")
    assert f[like][3] == 1.0 and f[like][4] == 1.0 and f[like][5] == 1.0
    assert f[0][6] == 1.0 and f[0][5] == 1.0
