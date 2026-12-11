from speechforge_ml.text import detokenize, normalize_text, sentence_ids, split_sentences, tokenize


def test_tokenize_keeps_offsets_and_contractions():
    text = "We don't need zero-tolerance rules, um, at all."
    toks = tokenize(text)
    assert [t.text for t in toks] == [
        "We", "don't", "need", "zero-tolerance", "rules", ",", "um", ",", "at", "all", ".",
    ]
    for t in toks:
        assert text[t.start : t.end] == t.text


def test_sentence_split_handles_abbreviations_and_initials():
    text = "Dr. Smith moved to the U.S. last year. It was hard! Was it worth it?"
    sents = [s.text for s in split_sentences(text)]
    assert sents == ["Dr. Smith moved to the U.S. last year.", "It was hard!", "Was it worth it?"]


def test_unpunctuated_text_is_force_split():
    text = " ".join(["word"] * 130)
    ids = sentence_ids(tokenize(text))
    assert max(ids) == 2  # 60 + 60 + 10 tokens


def test_detokenize_roundtrip_matches_tokenizer():
    pieces = ["Um", ",", "so", "we", "should", "—", "we", "must", "act", "."]
    text, spans = detokenize(pieces)
    assert text == "Um, so we should — we must act."
    assert [t.text for t in tokenize(text)] == pieces
    assert [text[s:e] for s, e in spans] == pieces


def test_normalize_text_quotes_and_whitespace():
    assert normalize_text("  It’s   “fine”  ") == "It's \"fine\""
