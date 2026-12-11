# Model card: SpeechForgeNet

**What it does.** SpeechForgeNet grades a speech transcript together with the timing of the audio. It has four heads:
1. a per-word **filler/disfluency tagger** (um, uh, discourse "like", "you know", repetitions, false starts);
2. a per-sentence **rhetorical role** classifier (thesis, claim, evidence, reasoning, rebuttal, transition, conclusion, other);
3. a **pacing** score (0-100) from 12 prosody features;
4. an **argument-structure** score (0-100).

**Architecture.** A word-level Transformer encoder (4 layers, d=192) feeds the filler tagger. A 2-layer sentence-level Transformer feeds the role classifier, and attention pooling feeds the regression heads. It has 4,261,133 parameters, weights are stored in fp16, and it runs on CPU.

**Training data.** The training corpus has 10,000 semi-synthetic speeches. The argument text comes from real, human-written arguments in [IBM Debater ArgQ-30k](https://huggingface.co/datasets/ibm-research/argument_quality_ranking_30k) (Gretz et al., AAAI 2020, CC-BY-3.0).
- **Claims** are those arguments.
- **Evidence, reasoning, rebuttals and conclusions** often contain them too, wrapped in varied framing such as "a 2019 study found that …", "Critics say …, but …" or "In short, …". The rest come from template banks.
- **Numbers** appear as digits, as words or as vague quantities.
- **Disfluencies and delivery timing** are simulated by code. Labels come from the generator, and a transparent rubric turns them into scores. See `ml/data/CORPUS_STATS.md`.

## Held-out test results

The test set has 1,500 speeches (249,445 words). They cover 15 motions never seen in training and also use held-out template phrasings.

### Filler words (word-level)

| detector | precision | recall | F1 |
|---|---|---|---|
| **SpeechForgeNet** | 0.856 | 0.970 | **0.910** |
| comma/position heuristic | 0.973 | 0.612 | 0.751 |
| naive filler lexicon | 0.836 | 0.800 | 0.818 |

- Accuracy on ambiguous words such as "like", "so", "right" and "kind of" (5,781 occurrences): model **0.809** vs heuristic 0.615.
- Filler events per speech, mean absolute error: model **1.14**, heuristic 2.03, lexicon 1.32.

### Sentence roles
Accuracy **0.907**, macro-F1 **0.915**.

| role | F1 |
|---|---|
| thesis | 0.974 |
| claim | 0.879 |
| evidence | 0.978 |
| reasoning | 0.821 |
| rebuttal | 0.872 |
| transition | 0.902 |
| conclusion | 0.949 |
| other | 0.943 |

### Scores (0-100 scale)

| head | MAE | Spearman | predict-the-mean MAE |
|---|---|---|---|
| pacing | **2.03** | 0.972 | 14.55 |
| structure | **6.99** | 0.903 | 17.23 |


## Hand-written speeches (out-of-template check)

The test split above is drawn from the same generator as the training data, so it rewards anything the model learned about the generator's habits. `ml/eval/` holds speeches written by hand, independently of the templates, with sentence-role labels. They use natural phrasing: numbers in words, conclusions that don't repeat the motion, rebuttals in many forms, few signposts and spoken fillers.
- **dev** was used to diagnose the generator.
- **holdout** was written before the generator was last revised and has not been used for tuning.

Both sets were written by the project's developer. They are a sanity check, not a substitute for a professionally annotated corpus.

| set | speeches | sentences | role accuracy | macro-F1 |
|---|---|---|---|---|
| holdout | 8 | 60 | **0.583** | 0.553 |
| dev | 16 | 126 | **0.651** | 0.705 |

Per-role results on the holdout set:

| role | sentences | precision | recall | F1 |
|---|---|---|---|---|
| thesis | 7 | 1.00 | 0.71 | 0.83 |
| claim | 12 | 0.36 | 0.75 | 0.49 |
| evidence | 11 | 1.00 | 0.27 | 0.43 |
| reasoning | 6 | 0.20 | 0.33 | 0.25 |
| rebuttal | 10 | 1.00 | 0.60 | 0.75 |
| transition | 1 | 0.00 | 0.00 | 0.00 |
| conclusion | 8 | 1.00 | 0.62 | 0.77 |
| other | 5 | 0.83 | 1.00 | 0.91 |

Most common confusions: evidence -> claim: 6; reasoning -> claim: 4; claim -> reasoning: 3; rebuttal -> claim: 2. The gap between these numbers and the test split shows how much of the test score comes from generator-specific phrasing.

### Latency
Measured end to end through `SpeechScorer.analyze` (tokenise, run the model, decode), on CPU with 2 threads over 200 test speeches: p50 **12.83 ms**, p95 **21.17 ms**.

## Limitations (read before relying on the scores)
- **The labels are synthetic.** Filler and role labels are exact for the generated text. Real speech is messier: see the hand-written results above for a realistic picture of sentence-role accuracy.
- **The pacing head learns a rubric** (rate, pause balance, rhythm). It does not learn from human judgements. In production its inputs come from an energy-based voice activity detector, not from the simulator.
- **The structure score reflects organisation** (thesis, supported claims, signposting, rebuttal, conclusion) and IBM's crowd quality ratings. It does not check facts.
- **Wispr Flow may remove "um/uh" from transcripts** before the model sees them. SpeechForge's OpenAI transcriber keeps them.
- English only.
