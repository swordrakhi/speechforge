"""Out-of-template check: sentence roles on hand-written speeches.

The corpus test split uses held-out templates, but every speech still comes from
the same generator, so a model can score well there by learning generator quirks.
ml/eval/handwritten.json holds speeches written independently of the
templates, with sentence-role labels. This module scores the model on them.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from .inference import SpeechScorer

DEFAULT_PATH = Path(__file__).resolve().parents[1] / "eval" / "handwritten.json"


def load(path: Path = DEFAULT_PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def evaluate_handwritten(scorer: SpeechScorer, path: Path = DEFAULT_PATH) -> dict:
    data = load(path)
    roles: list[str] = data["roles"]
    gold_all: list[str] = []
    pred_all: list[str] = []
    misaligned: list[str] = []
    errors: list[dict] = []
    for sp in data["speeches"]:
        gold = [r for r, _ in sp["sentences"]]
        text = " ".join(t for _, t in sp["sentences"])
        words = sum(len(t.split()) for _, t in sp["sentences"])
        analysis = scorer.analyze(text, duration_s=words / 2.4)  # ~145 wpm
        pred = [s.role for s in analysis.sentences]
        if len(pred) != len(gold):
            misaligned.append(sp["id"])
            continue
        gold_all += gold
        pred_all += pred
        errors += [{"speech": sp["id"], "gold": g, "pred": p, "text": t}
                   for (g, t), p in zip(sp["sentences"], pred, strict=True) if g != p]

    per_class = {}
    for role in roles:
        tp = sum(g == p == role for g, p in zip(gold_all, pred_all, strict=True))
        n_gold = gold_all.count(role)
        n_pred = pred_all.count(role)
        if n_gold == 0:
            continue
        prec = tp / n_pred if n_pred else 0.0
        rec = tp / n_gold
        per_class[role] = {"n": n_gold, "precision": round(prec, 3), "recall": round(rec, 3),
                           "f1": round(2 * prec * rec / (prec + rec), 3) if prec + rec else 0.0}
    correct = sum(g == p for g, p in zip(gold_all, pred_all, strict=True))
    return {
        "n_speeches": len(data["speeches"]) - len(misaligned),
        "n_sentences": len(gold_all),
        "accuracy": round(correct / max(1, len(gold_all)), 4),
        "macro_f1": round(sum(c["f1"] for c in per_class.values()) / max(1, len(per_class)), 4),
        "per_class": per_class,
        "most_common_confusions": [f"{g} -> {p}: {n}" for (g, p), n in
                                   Counter((e["gold"], e["pred"]) for e in errors).most_common(6)],
        "errors": errors,
        "misaligned": misaligned,
    }


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--artifacts", type=Path, default=Path("ml/artifacts"))
    ap.add_argument("--data", type=Path, default=DEFAULT_PATH)
    ap.add_argument("--show-errors", action="store_true")
    args = ap.parse_args()
    res = evaluate_handwritten(SpeechScorer(args.artifacts), args.data)
    errors = res.pop("errors")
    print(json.dumps(res, indent=2))
    if args.show_errors:
        for e in errors:
            print(f"  [{e['speech']}] {e['gold']} -> {e['pred']}: {e['text'][:90]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
