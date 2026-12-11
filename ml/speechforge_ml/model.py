"""SpeechForgeNet: one Transformer encoder with three kinds of output.

    tokens + lexical cues ─► Transformer encoder (4 layers) ─┬─► per-token filler/disfluency tagger
                                              ├─► mean-pool per sentence ─► sentence Transformer (2 layers)
                                              │        └─► per-sentence rhetorical-role classifier
                                              └─► attention pool (document vector)
    prosody (12 timing features) ─► MLP ──────────┬─► pacing score
    document vector + mean sentence vector ───────┴─► structure score

Outputs are logits for the classifiers and scores in [0, 1] for the
regressors (multiply by 100 for display).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

import torch
from torch import Tensor, nn

from .features import PROSODY_FEATURES
from .labels import ROLES
from .lexical import N_LEX


@dataclass
class ModelConfig:
    vocab_size: int
    d_model: int = 192
    n_heads: int = 4
    n_layers: int = 4
    n_sent_layers: int = 2
    ff_dim: int = 512
    dropout: float = 0.1
    max_len: int = 512
    max_sentences: int = 64
    n_roles: int = len(ROLES)
    n_prosody: int = len(PROSODY_FEATURES)
    n_lex: int = N_LEX
    prosody_mean: list[float] = field(default_factory=lambda: [0.0] * len(PROSODY_FEATURES))
    prosody_std: list[float] = field(default_factory=lambda: [1.0] * len(PROSODY_FEATURES))

    def to_dict(self) -> dict:
        return asdict(self)


def _encoder(cfg: ModelConfig, n_layers: int) -> nn.TransformerEncoder:
    layer = nn.TransformerEncoderLayer(
        cfg.d_model, cfg.n_heads, cfg.ff_dim, cfg.dropout,
        activation="gelu", batch_first=True, norm_first=True,
    )
    return nn.TransformerEncoder(layer, n_layers, enable_nested_tensor=False)


def _mlp(d_in: int, d_hidden: int, d_out: int, dropout: float) -> nn.Sequential:
    return nn.Sequential(nn.Linear(d_in, d_hidden), nn.GELU(), nn.Dropout(dropout), nn.Linear(d_hidden, d_out))


class SpeechForgeNet(nn.Module):
    def __init__(self, cfg: ModelConfig):
        super().__init__()
        self.cfg = cfg
        d = cfg.d_model
        self.tok_emb = nn.Embedding(cfg.vocab_size, d, padding_idx=0)
        self.pos_emb = nn.Embedding(cfg.max_len, d)
        self.lex_proj = nn.Linear(cfg.n_lex, d) if cfg.n_lex else None
        self.emb_drop = nn.Dropout(cfg.dropout)
        self.encoder = _encoder(cfg, cfg.n_layers)
        self.enc_norm = nn.LayerNorm(d)
        self.filler_head = _mlp(d, d, 2, cfg.dropout)

        self.sent_in = nn.Linear(d + 3, d)
        self.sent_pos_emb = nn.Embedding(cfg.max_sentences, d)
        self.sent_encoder = _encoder(cfg, cfg.n_sent_layers)
        self.sent_norm = nn.LayerNorm(d)
        self.role_head = _mlp(d, d, cfg.n_roles, cfg.dropout)

        self.pool_attn = nn.Linear(d, 1)
        self.prosody_mlp = nn.Sequential(nn.Linear(cfg.n_prosody, 64), nn.GELU(), nn.Linear(64, 64), nn.GELU())
        self.pacing_head = _mlp(d + 64, 128, 1, cfg.dropout)
        self.structure_head = _mlp(2 * d, 128, 1, cfg.dropout)

        self.register_buffer("prosody_mean", torch.tensor(cfg.prosody_mean, dtype=torch.float32))
        self.register_buffer("prosody_std", torch.tensor(cfg.prosody_std, dtype=torch.float32).clamp(min=1e-6))

    def forward(self, input_ids: Tensor, sent_ids: Tensor, prosody: Tensor, lex: Tensor | None = None) -> dict[str, Tensor]:
        """
        input_ids: (B, T) token ids, 0 = padding
        sent_ids:  (B, T) sentence index per token, -1 = padding
        prosody:   (B, P) raw prosody features (normalised inside the model)
        lex:       (B, T, n_lex) per-token lexical cues (see lexical.py)
        """
        B, T = input_ids.shape
        device = input_ids.device
        pad_mask = input_ids.eq(0)

        pos = torch.arange(T, device=device).clamp(max=self.cfg.max_len - 1)
        x = self.tok_emb(input_ids) + self.pos_emb(pos)[None]
        if self.lex_proj is not None:
            if lex is None:
                lex = torch.zeros(B, T, self.cfg.n_lex, device=device)
            x = x + self.lex_proj(lex)
        x = self.emb_drop(x)
        h = self.enc_norm(self.encoder(x, src_key_padding_mask=pad_mask))
        filler_logits = self.filler_head(h)

        # ---- sentence level
        S = max(1, int(sent_ids.max().item()) + 1)
        sidx = torch.arange(S, device=device)
        onehot = sent_ids.unsqueeze(1).eq(sidx[None, :, None]).float()  # (B, S, T)
        counts = onehot.sum(-1)
        sent_mask = counts > 0  # (B, S)
        sent_vec = onehot @ h / counts.clamp(min=1.0).unsqueeze(-1)
        n_sent = sent_mask.sum(-1).clamp(min=1)  # (B,)
        fidx = sidx[None].float().expand(B, S)
        rel = fidx / (n_sent - 1).clamp(min=1).unsqueeze(-1).float()
        is_first = fidx.eq(0).float()
        is_last = fidx.eq((n_sent - 1).unsqueeze(-1).float()).float()
        sent_x = self.sent_in(torch.cat([sent_vec, rel[..., None], is_first[..., None], is_last[..., None]], -1))
        sent_x = sent_x + self.sent_pos_emb(sidx.clamp(max=self.cfg.max_sentences - 1))[None]
        s = self.sent_norm(self.sent_encoder(sent_x, src_key_padding_mask=~sent_mask))
        role_logits = self.role_head(s)

        # ---- document level
        attn = self.pool_attn(h).squeeze(-1).masked_fill(pad_mask, float("-inf"))
        doc = (torch.softmax(attn, dim=-1).unsqueeze(-1) * h).sum(1)
        sent_mean = (s * sent_mask.unsqueeze(-1)).sum(1) / n_sent.unsqueeze(-1).float()
        pros = (prosody - self.prosody_mean) / self.prosody_std
        pacing = self.pacing_head(torch.cat([doc, self.prosody_mlp(pros)], -1)).squeeze(-1)
        structure = self.structure_head(torch.cat([doc, sent_mean], -1)).squeeze(-1)

        return {
            "filler_logits": filler_logits,
            "role_logits": role_logits,
            "sent_mask": sent_mask,
            "pacing": pacing,
            "structure": structure,
        }


def count_parameters(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)
