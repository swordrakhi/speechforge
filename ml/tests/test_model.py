import torch

from speechforge_ml.features import PROSODY_FEATURES
from speechforge_ml.labels import ROLES
from speechforge_ml.model import ModelConfig, SpeechForgeNet, count_parameters
from speechforge_ml.text import tokenize
from speechforge_ml.tokenizer import NUM, Vocab


def test_vocab_build_encode_roundtrip(tmp_path):
    vocab = Vocab.build(["We should, um, ban it.", "We should ban 50 things."], min_freq=1)
    ids = vocab.encode(tokenize("We should ban zebras 12."))
    assert ids[0] == vocab.stoi["we"]
    assert ids[3] == vocab.unk_id
    assert ids[4] == vocab.stoi[NUM]
    vocab.save(tmp_path / "v.json")
    assert Vocab.load(tmp_path / "v.json").itos == vocab.itos


def test_forward_shapes_and_padding_invariance():
    torch.manual_seed(0)
    cfg = ModelConfig(vocab_size=50, d_model=32, n_heads=2, n_layers=1, n_sent_layers=1, ff_dim=64, dropout=0.0)
    model = SpeechForgeNet(cfg).eval()
    ids = torch.tensor([[5, 6, 7, 8, 9, 10]])
    sids = torch.tensor([[0, 0, 0, 1, 1, 1]])
    pros = torch.randn(1, len(PROSODY_FEATURES))
    out = model(ids, sids, pros)
    assert out["filler_logits"].shape == (1, 6, 2)
    assert out["role_logits"].shape == (1, 2, len(ROLES))
    assert out["pacing"].shape == (1,)

    # padding a second, shorter example must not change the first one's outputs
    ids2 = torch.tensor([[5, 6, 7, 8, 9, 10], [11, 12, 0, 0, 0, 0]])
    sids2 = torch.tensor([[0, 0, 0, 1, 1, 1], [0, 0, -1, -1, -1, -1]])
    out2 = model(ids2, sids2, torch.cat([pros, pros]))
    assert torch.allclose(out["pacing"], out2["pacing"][:1], atol=1e-5)
    assert torch.allclose(out["role_logits"], out2["role_logits"][:1], atol=1e-5)
    assert out2["sent_mask"].tolist() == [[True, True], [True, False]]


def test_default_model_size_is_cpu_friendly():
    model = SpeechForgeNet(ModelConfig(vocab_size=15_000))
    assert 3_000_000 < count_parameters(model) < 8_000_000
