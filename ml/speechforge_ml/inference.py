"""Load a trained SpeechForgeNet and analyse transcripts (CPU, tens of ms).

    scorer = SpeechScorer("ml/artifacts")
    analysis = scorer.analyze(transcript, segments=vad_segments)

Speeches longer than the model's context window are split at sentence
boundaries and run as one batch. Per-token and per-sentence outputs are
concatenated, and the document scores are averaged weighted by length.
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass
from pathlib import Path

import torch

from .features import Segment, feature_vector, prosody_features, segments_from_text
from .labels import FILLED_PAUSES, ROLES
from .lexical import lexical_features
from .model import ModelConfig, SpeechForgeNet
from .text import Token, normalize_text, sentence_ids, split_sentences, tokenize
from .tokenizer import Vocab

DEFAULT_WPM_GUESS = 150.0


@dataclass(slots=True)
class FillerEvent:
    start: int
    end: int
    text: str
    kind: str  # filled_pause | discourse | repetition | false_start
    confidence: float


@dataclass(slots=True)
class SentenceResult:
    start: int
    end: int
    text: str
    role: str
    confidence: float


@dataclass(slots=True)
class Analysis:
    text: str
    n_words: int
    n_sentences: int
    fillers: list[FillerEvent]
    sentences: list[SentenceResult]
    prosody: dict[str, float]
    pacing_score: float
    structure_score: float
    pacing_estimated: bool
    inference_ms: float

    def to_dict(self) -> dict:
        return asdict(self)


def load_model(artifacts_dir: Path) -> tuple[SpeechForgeNet, Vocab, dict]:
    ckpt = torch.load(artifacts_dir / "speechforge_net.pt", map_location="cpu", weights_only=True)
    model = SpeechForgeNet(ModelConfig(**ckpt["config"]))
    state = {k: (v.float() if v.is_floating_point() else v) for k, v in ckpt["state_dict"].items()}
    model.load_state_dict(state)
    model.eval()
    return model, Vocab.load(artifacts_dir / "vocab.json"), ckpt.get("meta", {})


def _classify_event(words: list[Token], next_tok: Token | None, following: list[Token]) -> str:
    norms = [w.norm for w in words]
    if all(n in FILLED_PAUSES for n in norms):
        return "filled_pause"
    if next_tok is not None and next_tok.text in {"—", "-"}:
        return "false_start"
    if [f.norm for f in following[: len(words)]] == norms:
        return "repetition"
    return "discourse"


class SpeechScorer:
    def __init__(self, artifacts_dir: Path | str, threads: int | None = 2):
        if threads:
            torch.set_num_threads(threads)
        self.model, self.vocab, self.meta = load_model(Path(artifacts_dir))
        self.max_len = self.model.cfg.max_len
        self.version = f"speechforge-net@{self.meta.get('trained_at', 'unknown')}"
        self.analyze("Thank you for coming. Let me begin.", duration_s=3.0)  # warm up kernels

    def _chunks(self, sids: list[int]) -> list[tuple[int, int]]:
        """Token ranges that end on sentence boundaries and fit the context window."""
        bounds = [i for i in range(1, len(sids)) if sids[i] != sids[i - 1]] + [len(sids)]
        chunks, start, prev = [], 0, 0
        for b in bounds:
            if b - start > self.max_len and prev > start:
                chunks.append((start, prev))
                start = prev
            prev = b
        chunks.append((start, len(sids)))
        # a single sentence can never exceed MAX_SENT_TOKENS, but guard anyway
        out = []
        for a, b in chunks:
            out += [(i, min(b, i + self.max_len)) for i in range(a, b, self.max_len)]
        return out

    @torch.inference_mode()
    def analyze(self, transcript: str, segments: list[Segment] | None = None,
                duration_s: float | None = None, filler_threshold: float = 0.5) -> Analysis:
        t0 = time.perf_counter()
        text = normalize_text(transcript)
        toks = tokenize(text)
        if not any(t.is_word for t in toks):
            return Analysis(text, 0, 0, [], [], prosody_features([], 0, 0), 0.0, 0.0, True, 0.0)
        sids = sentence_ids(toks)
        n_sent = max(sids) + 1
        n_words = sum(1 for t in toks if t.is_word)

        estimated = not segments
        if segments:
            feats = prosody_features(segments, n_words, n_sent)
        else:
            dur = duration_s if duration_s and duration_s > 0 else n_words / DEFAULT_WPM_GUESS * 60.0
            feats = prosody_features(segments_from_text(n_words, n_sent, dur), n_words, n_sent)

        chunks = self._chunks(sids)
        B, T = len(chunks), max(b - a for a, b in chunks)
        input_ids = torch.zeros(B, T, dtype=torch.long)
        chunk_sids = torch.full((B, T), -1, dtype=torch.long)
        lex = torch.zeros(B, T, self.model.cfg.n_lex, dtype=torch.float32)
        for i, (a, b) in enumerate(chunks):
            input_ids[i, : b - a] = torch.tensor(self.vocab.encode(toks[a:b]))
            chunk_sids[i, : b - a] = torch.tensor([s - sids[a] for s in sids[a:b]])
            if self.model.cfg.n_lex:
                lex[i, : b - a] = torch.tensor(lexical_features(toks[a:b]), dtype=torch.float32)
        prosody = torch.tensor([feature_vector(feats)] * B, dtype=torch.float32)
        out = self.model(input_ids, chunk_sids, prosody, lex)

        filler_p = torch.softmax(out["filler_logits"], -1)[..., 1]
        role_p = torch.softmax(out["role_logits"], -1)
        token_prob: list[float] = []
        sent_probs: list[torch.Tensor] = []
        weights = []
        for i, (a, b) in enumerate(chunks):
            token_prob += filler_p[i, : b - a].tolist()
            n_chunk_sent = int(out["sent_mask"][i].sum())
            sent_probs += list(role_p[i, :n_chunk_sent])
            weights.append(b - a)
        w = torch.tensor(weights, dtype=torch.float32) / sum(weights)
        pacing = float((out["pacing"].clamp(0, 1) * w).sum()) * 100.0
        structure = float((out["structure"].clamp(0, 1) * w).sum()) * 100.0

        # filler events: runs of flagged words not broken by sentence ends
        fillers: list[FillerEvent] = []
        word_idx = [i for i, t in enumerate(toks) if t.is_word]
        run: list[int] = []

        def flush() -> None:
            if not run:
                return
            words = [toks[i] for i in run]
            nxt = toks[run[-1] + 1] if run[-1] + 1 < len(toks) else None
            following = [toks[i] for i in word_idx if i > run[-1]][: len(run)]
            fillers.append(FillerEvent(
                start=words[0].start, end=words[-1].end, text=text[words[0].start : words[-1].end],
                kind=_classify_event(words, nxt, following),
                confidence=round(sum(token_prob[i] for i in run) / len(run), 3),
            ))
            run.clear()

        for i in word_idx:
            if token_prob[i] >= filler_threshold:
                if run and sids[i] != sids[run[-1]]:
                    flush()
                run.append(i)
            else:
                flush()
        flush()

        sentences = []
        for s, probs in zip(split_sentences(text, toks), sent_probs, strict=False):
            conf, idx = probs.max(-1)
            sentences.append(SentenceResult(s.start, s.end, s.text, ROLES[int(idx)], round(float(conf), 3)))

        return Analysis(
            text=text,
            n_words=n_words,
            n_sentences=n_sent,
            fillers=fillers,
            sentences=sentences,
            prosody={k: round(v, 4) for k, v in feats.items()},
            pacing_score=round(pacing, 1),
            structure_score=round(structure, 1),
            pacing_estimated=estimated,
            inference_ms=round((time.perf_counter() - t0) * 1000, 2),
        )
