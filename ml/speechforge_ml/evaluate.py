"""Evaluate an exported SpeechForgeNet on the held-out test split.

    python -m speechforge_ml.evaluate --corpus ml/data/corpus --artifacts ml/artifacts

The test speeches cover 15 IBM motions that never appear in training, and
they also use held-out phrasing templates. The evaluator compares the model
against two rule-based filler detectors and against a predict-the-mean
regressor, measures CPU inference latency, and writes metrics.json and
MODEL_CARD.md next to the weights.
"""

from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

import numpy as np
import torch

from .baseline import heuristic_tags, lexicon_tags
from .dataset import IGNORE, collate, encode_record, load_jsonl
from .handwritten import DEFAULT_PATH as HANDWRITTEN_DEV
from .handwritten import evaluate_handwritten
from .inference import SpeechScorer, load_model
from .labels import ROLES
from .text import tokenize
from .train import make_batches

HANDWRITTEN_HOLDOUT = HANDWRITTEN_DEV.with_name("handwritten_holdout.json")

AMBIGUOUS = {"like", "so", "right", "well", "actually", "basically", "literally", "kind", "sort", "know", "mean", "okay"}


def prf(pred: np.ndarray, gold: np.ndarray) -> dict[str, float]:
    tp = int(((pred == 1) & (gold == 1)).sum())
    fp = int(((pred == 1) & (gold == 0)).sum())
    fn = int(((pred == 0) & (gold == 1)).sum())
    p = tp / max(1, tp + fp)
    r = tp / max(1, tp + fn)
    return {"precision": round(p, 4), "recall": round(r, 4), "f1": round(2 * p * r / max(1e-9, p + r), 4)}


def _rank(x: np.ndarray) -> np.ndarray:
    order = x.argsort()
    ranks = np.empty(len(x))
    ranks[order] = np.arange(len(x))
    return ranks


def regression(pred: np.ndarray, gold: np.ndarray) -> dict[str, float]:
    return {
        "mae": round(float(np.abs(pred - gold).mean()), 3),
        "rmse": round(float(np.sqrt(((pred - gold) ** 2).mean())), 3),
        "pearson": round(float(np.corrcoef(pred, gold)[0, 1]), 4),
        "spearman": round(float(np.corrcoef(_rank(pred), _rank(gold))[0, 1]), 4),
    }


def _events(tags: list[int], toks) -> int:
    n, prev = 0, 0
    for tag, t in zip(tags, toks, strict=False):
        if t.is_word:
            n += int(tag == 1 and prev == 0)
            prev = tag
    return n


@torch.no_grad()
def evaluate(corpus: Path, artifacts: Path, split: str = "test", latency_samples: int = 200) -> dict:
    model, vocab, meta = load_model(artifacts)
    recs = load_jsonl(corpus / f"{split}.jsonl")
    val_recs = load_jsonl(corpus / "val.jsonl")
    data = [encode_record(r, vocab, model.cfg.max_len) for r in recs]

    model_tags: list[np.ndarray] = [np.zeros(0)] * len(data)
    role_pred, role_gold = [], []
    pace_pred, struct_pred = np.zeros(len(data)), np.zeros(len(data))
    for b in make_batches([len(e.input_ids) for e in data], 64, random.Random(0), shuffle=False):
        batch = collate([data[i] for i in b])
        out = model(batch["input_ids"], batch["sent_ids"], batch["prosody"], batch["lex"])
        pred = out["filler_logits"].argmax(-1)
        for row, i in enumerate(b):
            model_tags[i] = pred[row, : len(data[i].input_ids)].numpy()
        valid = batch["roles"] != IGNORE
        role_pred += out["role_logits"].argmax(-1)[valid].tolist()
        role_gold += batch["roles"][valid].tolist()
        pace_pred[b] = out["pacing"].clamp(0, 1).numpy() * 100
        struct_pred[b] = out["structure"].clamp(0, 1).numpy() * 100

    gold_w, model_w, lex_w, heur_w = [], [], [], []
    amb_gold, amb_model, amb_heur = [], [], []
    ev_gold, ev_model, ev_lex, ev_heur = [], [], [], []
    for rec, enc, mt in zip(recs, data, model_tags, strict=True):
        toks = tokenize(rec["text"])[: len(enc.input_ids)]
        lex, heur = lexicon_tags(toks), heuristic_tags(toks)
        for i, t in enumerate(toks):
            if not t.is_word:
                continue
            gold_w.append(enc.filler[i])
            model_w.append(int(mt[i]))
            lex_w.append(lex[i])
            heur_w.append(heur[i])
            if t.norm in AMBIGUOUS:
                amb_gold.append(enc.filler[i])
                amb_model.append(int(mt[i]))
                amb_heur.append(heur[i])
        ev_gold.append(_events(enc.filler, toks))
        ev_model.append(_events([int(x) for x in mt], toks))
        ev_lex.append(_events(lex, toks))
        ev_heur.append(_events(heur, toks))

    gold_w_a = np.array(gold_w)
    ev_gold_a = np.array(ev_gold)
    filler = {
        "token_level": {
            "model": prf(np.array(model_w), gold_w_a),
            "heuristic_baseline": prf(np.array(heur_w), gold_w_a),
            "lexicon_baseline": prf(np.array(lex_w), gold_w_a),
        },
        "ambiguous_words_accuracy": {
            "n": len(amb_gold),
            "model": round(float((np.array(amb_model) == np.array(amb_gold)).mean()), 4),
            "heuristic_baseline": round(float((np.array(amb_heur) == np.array(amb_gold)).mean()), 4),
        },
        "events_per_speech_mae": {
            "model": round(float(np.abs(np.array(ev_model) - ev_gold_a).mean()), 3),
            "heuristic_baseline": round(float(np.abs(np.array(ev_heur) - ev_gold_a).mean()), 3),
            "lexicon_baseline": round(float(np.abs(np.array(ev_lex) - ev_gold_a).mean()), 3),
        },
    }

    rp, rg = np.array(role_pred), np.array(role_gold)
    per_class = {}
    for k, name in enumerate(ROLES):
        per_class[name] = prf((rp == k).astype(int), (rg == k).astype(int))["f1"]
    confusion = [[int(((rg == i) & (rp == j)).sum()) for j in range(len(ROLES))] for i in range(len(ROLES))]
    roles = {
        "accuracy": round(float((rp == rg).mean()), 4),
        "macro_f1": round(float(np.mean(list(per_class.values()))), 4),
        "per_class_f1": per_class,
        "confusion": {"labels": ROLES, "matrix": confusion},
    }

    pace_gold = np.array([r["pacing"] for r in recs])
    struct_gold = np.array([r["structure"] for r in recs])
    pace_mean = float(np.mean([r["pacing"] for r in val_recs]))
    struct_mean = float(np.mean([r["structure"] for r in val_recs]))
    scores = {
        "pacing": {"model": regression(pace_pred, pace_gold),
                   "mean_baseline_mae": round(float(np.abs(pace_mean - pace_gold).mean()), 3)},
        "structure": {"model": regression(struct_pred, struct_gold),
                      "mean_baseline_mae": round(float(np.abs(struct_mean - struct_gold).mean()), 3)},
    }

    scorer = SpeechScorer(artifacts, threads=2)
    timings = []
    for rec in recs[:latency_samples]:
        t0 = time.perf_counter()
        scorer.analyze(rec["text"], duration_s=rec["prosody"]["duration_min"] * 60)
        timings.append((time.perf_counter() - t0) * 1000)
    latency = {
        "samples": len(timings),
        "threads": 2,
        "p50_ms": round(float(np.percentile(timings, 50)), 2),
        "p95_ms": round(float(np.percentile(timings, 95)), 2),
        "max_ms": round(float(np.max(timings)), 2),
    }

    handwritten = handwritten_results(scorer)

    return {
        "split": split,
        "n_speeches": len(recs),
        "n_word_tokens": len(gold_w),
        "model_meta": meta,
        "filler": filler,
        "roles": roles,
        "scores": scores,
        "latency_cpu": latency,
        "handwritten": handwritten,
    }


def handwritten_results(scorer: SpeechScorer) -> dict:
    out = {}
    for name, path in (("holdout", HANDWRITTEN_HOLDOUT), ("dev", HANDWRITTEN_DEV)):
        if path.exists():
            res = evaluate_handwritten(scorer, path)
            res.pop("errors")
            out[name] = res
    return out


def _handwritten_section(m: dict) -> str:
    hw = m.get("handwritten") or {}
    if not hw:
        return ""
    rows = "\n".join(
        f"| {name} | {r['n_speeches']} | {r['n_sentences']} | **{r['accuracy']:.3f}** | {r['macro_f1']:.3f} |"
        for name, r in hw.items()
    )
    ref = hw.get("holdout") or next(iter(hw.values()))
    per_role = "\n".join(f"| {k} | {v['n']} | {v['precision']:.2f} | {v['recall']:.2f} | {v['f1']:.2f} |"
                          for k, v in ref["per_class"].items())
    confusions = "; ".join(ref["most_common_confusions"][:4]) or "none"
    return f"""
## Hand-written speeches (out-of-template check)

The test split above is drawn from the same generator as the training data, so it rewards anything the model learned about the generator's habits. `ml/eval/` holds speeches written by hand, independently of the templates, with sentence-role labels. They use natural phrasing: numbers in words, conclusions that don't repeat the motion, rebuttals in many forms, few signposts and spoken fillers.
- **dev** was used to diagnose the generator.
- **holdout** was written before the generator was last revised and has not been used for tuning.

Both sets were written by the project's developer. They are a sanity check, not a substitute for a professionally annotated corpus.

| set | speeches | sentences | role accuracy | macro-F1 |
|---|---|---|---|---|
{rows}

Per-role results on the {'holdout' if 'holdout' in hw else 'dev'} set:

| role | sentences | precision | recall | F1 |
|---|---|---|---|---|
{per_role}

Most common confusions: {confusions}. The gap between these numbers and the test split shows how much of the test score comes from generator-specific phrasing.
"""


def model_card(m: dict, n_params: int) -> str:
    f = m["filler"]["token_level"]
    amb = m["filler"]["ambiguous_words_accuracy"]
    ev = m["filler"]["events_per_speech_mae"]
    r = m["roles"]
    s = m["scores"]
    lat = m["latency_cpu"]
    role_rows = "\n".join(f"| {k} | {v:.3f} |" for k, v in r["per_class_f1"].items())
    return f"""# Model card: SpeechForgeNet

**What it does.** SpeechForgeNet grades a speech transcript together with the timing of the audio. It has four heads:
1. a per-word **filler/disfluency tagger** (um, uh, discourse "like", "you know", repetitions, false starts);
2. a per-sentence **rhetorical role** classifier ({", ".join(ROLES)});
3. a **pacing** score (0-100) from 12 prosody features;
4. an **argument-structure** score (0-100).

**Architecture.** A word-level Transformer encoder (4 layers, d=192) feeds the filler tagger. A 2-layer sentence-level Transformer feeds the role classifier, and attention pooling feeds the regression heads. It has {n_params:,} parameters, weights are stored in fp16, and it runs on CPU.

**Training data.** The training corpus has {m["model_meta"].get("n_train", "?"):,} semi-synthetic speeches. The argument text comes from real, human-written arguments in [IBM Debater ArgQ-30k](https://huggingface.co/datasets/ibm-research/argument_quality_ranking_30k) (Gretz et al., AAAI 2020, CC-BY-3.0).
- **Claims** are those arguments.
- **Evidence, reasoning, rebuttals and conclusions** often contain them too, wrapped in varied framing such as "a 2019 study found that …", "Critics say …, but …" or "In short, …". The rest come from template banks.
- **Numbers** appear as digits, as words or as vague quantities.
- **Disfluencies and delivery timing** are simulated by code. Labels come from the generator, and a transparent rubric turns them into scores. See `ml/data/CORPUS_STATS.md`.

## Held-out test results

The test set has {m["n_speeches"]:,} speeches ({m["n_word_tokens"]:,} words). They cover 15 motions never seen in training and also use held-out template phrasings.

### Filler words (word-level)

| detector | precision | recall | F1 |
|---|---|---|---|
| **SpeechForgeNet** | {f["model"]["precision"]:.3f} | {f["model"]["recall"]:.3f} | **{f["model"]["f1"]:.3f}** |
| comma/position heuristic | {f["heuristic_baseline"]["precision"]:.3f} | {f["heuristic_baseline"]["recall"]:.3f} | {f["heuristic_baseline"]["f1"]:.3f} |
| naive filler lexicon | {f["lexicon_baseline"]["precision"]:.3f} | {f["lexicon_baseline"]["recall"]:.3f} | {f["lexicon_baseline"]["f1"]:.3f} |

- Accuracy on ambiguous words such as "like", "so", "right" and "kind of" ({amb["n"]:,} occurrences): model **{amb["model"]:.3f}** vs heuristic {amb["heuristic_baseline"]:.3f}.
- Filler events per speech, mean absolute error: model **{ev["model"]:.2f}**, heuristic {ev["heuristic_baseline"]:.2f}, lexicon {ev["lexicon_baseline"]:.2f}.

### Sentence roles
Accuracy **{r["accuracy"]:.3f}**, macro-F1 **{r["macro_f1"]:.3f}**.

| role | F1 |
|---|---|
{role_rows}

### Scores (0-100 scale)

| head | MAE | Spearman | predict-the-mean MAE |
|---|---|---|---|
| pacing | **{s["pacing"]["model"]["mae"]:.2f}** | {s["pacing"]["model"]["spearman"]:.3f} | {s["pacing"]["mean_baseline_mae"]:.2f} |
| structure | **{s["structure"]["model"]["mae"]:.2f}** | {s["structure"]["model"]["spearman"]:.3f} | {s["structure"]["mean_baseline_mae"]:.2f} |

{_handwritten_section(m)}
### Latency
Measured end to end through `SpeechScorer.analyze` (tokenise, run the model, decode), on CPU with {lat["threads"]} threads over {lat["samples"]} test speeches: p50 **{lat["p50_ms"]} ms**, p95 **{lat["p95_ms"]} ms**.

## Limitations (read before relying on the scores)
- **The labels are synthetic.** Filler and role labels are exact for the generated text. Real speech is messier: see the hand-written results above for a realistic picture of sentence-role accuracy.
- **The pacing head learns a rubric** (rate, pause balance, rhythm). It does not learn from human judgements. In production its inputs come from an energy-based voice activity detector, not from the simulator.
- **The structure score reflects organisation** (thesis, supported claims, signposting, rebuttal, conclusion) and IBM's crowd quality ratings. It does not check facts.
- **Wispr Flow may remove "um/uh" from transcripts** before the model sees them. SpeechForge's OpenAI transcriber keeps them.
- English only.
"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus", type=Path, default=Path("ml/data/corpus"))
    ap.add_argument("--artifacts", type=Path, default=Path("ml/artifacts"))
    ap.add_argument("--split", default="test")
    ap.add_argument("--latency-samples", type=int, default=200)
    args = ap.parse_args(argv)

    torch.set_num_threads(4)
    metrics = evaluate(args.corpus, args.artifacts, args.split, args.latency_samples)
    model, _, _ = load_model(args.artifacts)
    n_params = sum(p.numel() for p in model.parameters())
    (args.artifacts / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    (args.artifacts / "MODEL_CARD.md").write_text(model_card(metrics, n_params), encoding="utf-8", newline="\n")
    print(json.dumps({k: metrics[k] for k in ("filler", "scores", "latency_cpu")}, indent=2))
    print(f"roles: accuracy {metrics['roles']['accuracy']}, macro-F1 {metrics['roles']['macro_f1']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
