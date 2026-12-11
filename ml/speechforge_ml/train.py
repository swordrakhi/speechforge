"""Train SpeechForgeNet on CPU.

    python -m speechforge_ml.train --corpus ml/data/corpus --out ml/artifacts

The checkpoint with the best validation loss is written to
<out>/speechforge_net.pt (fp16 weights + config), together with vocab.json
and training_log.json.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from .dataset import IGNORE, Encoded, collate, encode_record, load_jsonl
from .features import PROSODY_FEATURES
from .labels import ROLES
from .model import ModelConfig, SpeechForgeNet, count_parameters
from .tokenizer import Vocab

LOSS_WEIGHTS = {"filler": 1.0, "role": 1.0, "pacing": 20.0, "structure": 20.0}
FILLER_CLASS_WEIGHT = torch.tensor([1.0, 2.0])


def make_batches(lengths: list[int], batch_size: int, rng: random.Random, shuffle: bool = True) -> list[list[int]]:
    """Length-bucketed batches: much less padding, still well shuffled."""
    idx = list(range(len(lengths)))
    if shuffle:
        rng.shuffle(idx)
    out: list[list[int]] = []
    chunk = batch_size * 50
    for i in range(0, len(idx), chunk):
        group = sorted(idx[i : i + chunk], key=lambda j: lengths[j])
        out += [group[k : k + batch_size] for k in range(0, len(group), batch_size)]
    if shuffle:
        rng.shuffle(out)
    return out


def compute_loss(out: dict, batch: dict) -> tuple[torch.Tensor, dict[str, float]]:
    filler_ce = F.cross_entropy(
        out["filler_logits"].reshape(-1, 2), batch["filler"].reshape(-1),
        weight=FILLER_CLASS_WEIGHT, ignore_index=IGNORE,
    )
    role_ce = F.cross_entropy(
        out["role_logits"].reshape(-1, len(ROLES)), batch["roles"].reshape(-1),
        ignore_index=IGNORE, label_smoothing=0.05,
    )
    pacing = F.mse_loss(out["pacing"], batch["pacing"])
    structure = F.mse_loss(out["structure"], batch["structure"])
    loss = (LOSS_WEIGHTS["filler"] * filler_ce + LOSS_WEIGHTS["role"] * role_ce
            + LOSS_WEIGHTS["pacing"] * pacing + LOSS_WEIGHTS["structure"] * structure)
    return loss, {"filler": filler_ce.item(), "role": role_ce.item(), "pacing": pacing.item(), "structure": structure.item()}


@torch.no_grad()
def validate(model: SpeechForgeNet, data: list[Encoded], batch_size: int = 64) -> dict[str, float]:
    model.eval()
    lengths = [len(e.input_ids) for e in data]
    tot = {"loss": 0.0, "filler": 0.0, "role": 0.0, "pacing": 0.0, "structure": 0.0}
    tp = fp = fn = 0
    role_ok = role_n = 0
    pace_err: list[float] = []
    struct_err: list[float] = []
    batches = make_batches(lengths, batch_size, random.Random(0), shuffle=False)
    for b in batches:
        batch = collate([data[i] for i in b])
        out = model(batch["input_ids"], batch["sent_ids"], batch["prosody"], batch["lex"])
        loss, parts = compute_loss(out, batch)
        tot["loss"] += loss.item() * len(b)
        for k, v in parts.items():
            tot[k] += v * len(b)
        pred = out["filler_logits"].argmax(-1)
        gold = batch["filler"]
        words = batch["word_mask"]
        tp += int(((pred == 1) & (gold == 1) & words).sum())
        fp += int(((pred == 1) & (gold == 0) & words).sum())
        fn += int(((pred == 0) & (gold == 1) & words).sum())
        valid = batch["roles"] != IGNORE
        role_ok += int((out["role_logits"].argmax(-1)[valid] == batch["roles"][valid]).sum())
        role_n += int(valid.sum())
        pace_err += (out["pacing"] - batch["pacing"]).abs().mul(100).tolist()
        struct_err += (out["structure"] - batch["structure"]).abs().mul(100).tolist()
    n = len(data)
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    return {
        **{k: v / n for k, v in tot.items()},
        "filler_f1": 2 * prec * rec / max(1e-9, prec + rec),
        "role_acc": role_ok / max(1, role_n),
        "pacing_mae": float(np.mean(pace_err)),
        "structure_mae": float(np.mean(struct_err)),
    }


def save_checkpoint(path: Path, model: SpeechForgeNet, meta: dict) -> None:
    state = {k: (v.half() if v.is_floating_point() and not k.startswith("prosody_") else v)
             for k, v in model.state_dict().items()}
    torch.save({"config": model.cfg.to_dict(), "state_dict": state, "meta": meta}, path)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus", type=Path, default=Path("ml/data/corpus"))
    ap.add_argument("--out", type=Path, default=Path("ml/artifacts"))
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=7e-4)
    ap.add_argument("--max-len", type=int, default=512)
    ap.add_argument("--vocab-size", type=int, default=15_000)
    ap.add_argument("--patience", type=int, default=2)
    ap.add_argument("--limit", type=int, default=None, help="use only N train / N//10 val records (smoke tests)")
    ap.add_argument("--d-model", type=int, default=192)
    ap.add_argument("--layers", type=int, default=4)
    ap.add_argument("--seed", type=int, default=13)
    ap.add_argument("--threads", type=int, default=os.cpu_count() or 4)
    args = ap.parse_args(argv)

    torch.manual_seed(args.seed)
    rng = random.Random(args.seed)
    torch.set_num_threads(args.threads)
    args.out.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    train_recs = load_jsonl(args.corpus / "train.jsonl", args.limit)
    val_recs = load_jsonl(args.corpus / "val.jsonl", args.limit // 10 if args.limit else None)
    vocab = Vocab.build((r["text"] for r in train_recs), max_size=args.vocab_size)
    vocab.save(args.out / "vocab.json")
    train = [encode_record(r, vocab, args.max_len) for r in train_recs]
    val = [encode_record(r, vocab, args.max_len) for r in val_recs]
    pros = np.array([e.prosody for e in train], dtype=np.float64)

    cfg = ModelConfig(
        vocab_size=len(vocab), d_model=args.d_model, n_layers=args.layers, max_len=args.max_len,
        prosody_mean=pros.mean(0).tolist(), prosody_std=pros.std(0).tolist(),
    )
    model = SpeechForgeNet(cfg)
    print(f"data: {len(train):,} train / {len(val):,} val speeches, vocab {len(vocab):,}, "
          f"params {count_parameters(model):,} ({time.perf_counter() - t0:.1f}s)")

    lengths = [len(e.input_ids) for e in train]
    steps_per_epoch = math.ceil(len(train) / args.batch_size)
    total_steps = steps_per_epoch * args.epochs
    warmup = max(1, int(0.05 * total_steps))
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1.0, (s + 1) / warmup) * max(0.05, 0.5 * (1 + math.cos(math.pi * min(1.0, s / total_steps))))
    )

    history = []
    best_loss, best_epoch, bad_epochs = float("inf"), -1, 0
    for epoch in range(1, args.epochs + 1):
        model.train()
        te = time.perf_counter()
        running: dict[str, float] = {}
        for step, b in enumerate(make_batches(lengths, args.batch_size, rng), 1):
            batch = collate([train[i] for i in b])
            out = model(batch["input_ids"], batch["sent_ids"], batch["prosody"], batch["lex"])
            loss, parts = compute_loss(out, batch)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            for k, v in {"loss": loss.item(), **parts}.items():
                running[k] = running.get(k, 0.0) * 0.98 + v * 0.02 if k in running else v
            if step % 50 == 0 or step == steps_per_epoch:
                print(f"epoch {epoch} step {step}/{steps_per_epoch} " + " ".join(f"{k}={v:.4f}" for k, v in running.items()),
                      flush=True)
        metrics = validate(model, val)
        metrics.update(epoch=epoch, train_loss=running.get("loss", 0.0), seconds=round(time.perf_counter() - te, 1))
        history.append(metrics)
        print("val " + json.dumps({k: round(v, 4) if isinstance(v, float) else v for k, v in metrics.items()}), flush=True)
        if metrics["loss"] < best_loss - 1e-4:
            best_loss, best_epoch, bad_epochs = metrics["loss"], epoch, 0
            save_checkpoint(args.out / "speechforge_net.pt", model, {
                "trained_at": datetime.now(UTC).isoformat(timespec="seconds"),
                "epoch": epoch,
                "corpus_source": train_recs[0].get("source", "unknown") if train_recs else "unknown",
                "n_train": len(train),
                "prosody_features": list(PROSODY_FEATURES),
                "roles": ROLES,
            })
        else:
            bad_epochs += 1
            if bad_epochs >= args.patience:
                print(f"early stop: no val improvement for {args.patience} epochs")
                break

    log = {"best_epoch": best_epoch, "best_val_loss": best_loss, "args": {k: str(v) for k, v in vars(args).items()},
           "history": history, "total_seconds": round(time.perf_counter() - t0, 1)}
    (args.out / "training_log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
    print(f"best epoch {best_epoch} (val loss {best_loss:.4f}); total {log['total_seconds']}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
