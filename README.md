# SpeechForge

An AI public-speaking coach.

- **Practice.** Give a speech into your microphone. SpeechForge transcribes it live through **Wispr Flow** and scores your **pacing**, **filler words** and **argument structure**, with feedback back **within 2 seconds of when you stop**.
- **Mock debates.** Debate an **OpenAI-powered opponent** that listens to your argument, finds its weakest claim and rebuts you live, round by round, before a judge scores the debate.

Built with React + TypeScript, FastAPI, PyTorch and PostgreSQL. It runs on Docker locally and deploys to AWS (ECS Fargate, RDS, CloudFront) with Terraform.

## What it does

| | |
| --- | --- |
| **Live practice** | Streams 16 kHz audio over a WebSocket. Shows a live level meter, speaking pace and partial transcript while you talk. When you stop, the transcript is finalized and scored. |
| **Scored feedback** | Overall score plus pacing, fillers and structure. Includes words per minute, pauses and every filler highlighted in the transcript. Each sentence is labelled with its role (thesis, claim, evidence…), unsupported claims are flagged, and you get ranked coaching tips. |
| **Mock debates** | Pick a motion, a side and a difficulty. Speak or type each round (opening, rebuttal, closing). The agent first analyses your speech with SpeechForge's own model, then streams a targeted rebuttal, which can be read aloud. A judge gives a structured verdict at the end. |
| **History** | Score trends over time, averages, your most common fillers and every past session. |
| **No keys needed to try it** | A mock transcriber plus text and upload modes, and an offline debate opponent, so the whole app works without API keys. |

## Quick start

```bash
cp .env.example .env     # optional: add WISPR_API_KEY / OPENAI_API_KEY and set TRANSCRIBER
docker compose up --build
```

Open http://localhost:8080 for the landing page; **Sign in** (or http://localhost:8080/app) opens the app. Create an account and try **Practice → Paste a transcript**, or record with a real transcriber configured. Browsers only allow the microphone on `https://` or `localhost`.

### Without Docker

```bash
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
make install                                             # torch (CPU), ml + backend editable, frontend deps
cd backend && DATABASE_URL=sqlite+aiosqlite:///./dev.db AUTO_CREATE_TABLES=true uvicorn app.main:app --reload
cd frontend && npm run dev                               # http://localhost:5173/app/ (proxies /api and /ws to :8000)
```

### Configuration

| Variable | Purpose |
| --- | --- |
| `TRANSCRIBER` | `wispr` (Wispr Flow, primary), `openai` (OpenAI realtime, verbatim) or `mock` |
| `TRANSCRIBER_FALLBACK` | File transcriber used if the live one fails (`openai` or `none`) |
| `WISPR_API_KEY` | Wispr Flow API key (platform.wisprflow.ai) |
| `OPENAI_API_KEY` | Enables the OpenAI debate agent and judge, plus OpenAI transcription |
| `OPENAI_DEBATE_MODEL` | Debate and judge model (default `gpt-6.2-sol`) |
| `JWT_SECRET` | Token signing key. Required (≥32 chars) when `ENVIRONMENT=prod` |

See [`.env.example`](.env.example) for the rest.

## How it works

```
Browser mic ─AudioWorklet─► 1 s PCM16 frames ─WS /ws/live─► FastAPI
                                                              ├─► Wispr Flow (streams while you talk)
                                                              ├─► energy VAD → pauses, live WPM
   feedback ◄──────────── score ◄── SpeechForgeNet ◄──────────┘   (on stop: commit → transcript)
```

How it meets the two-second budget:
- **Transcription runs while you speak.** Each second of audio goes to the provider as it's recorded, so at Stop only the commit round trip is left.
- **Scoring is fast.** A 4.3M-parameter PyTorch model scores on CPU in about 10–30 ms.
- **Saving happens after the reply.** The database write runs once your feedback has already been sent.

If the live provider fails, the buffered audio is retried once through OpenAI file transcription.

The full design is in [docs/architecture.md](docs/architecture.md): the pipeline, the model, the providers, the debate agent's tool loop, the data model and security.

### Latency

`scripts/bench_latency.py` replays WAV speeches through `/ws/live` like the browser does, and times **stop → feedback** at the client:

Measured on a laptop CPU (Intel Core Ultra 7) with the mock transcriber: 12 sessions, four synthesized speeches of 16–45 s, three rounds each.

| | p50 | p95 | max |
| --- | --- | --- | --- |
| stop → feedback (client) | 11.8 ms | 15.8 ms | 17.6 ms |

With the mock transcriber, these numbers cover the network, VAD, model and serialisation. With Wispr or OpenAI, add the provider's commit round trip. Measure it with your keys:

```bash
make fixtures                                        # Windows TTS → scripts/fixtures/*.wav
TRANSCRIBER=wispr docker compose up -d
python scripts/bench_latency.py --base http://localhost:8080 --speed 1
```

## The model

**SpeechForgeNet** (`ml/`) is a multi-task PyTorch Transformer:
- a word-level encoder that tags fillers and disfluencies (um/uh, discourse "like" / "you know", repetitions, false starts);
- a sentence-level encoder that classifies each sentence's argumentative role;
- regression heads that combine the text with 12 prosody features to grade pacing and structure.

It was trained on **10,000 speeches**, with 1,000 for validation and 1,500 for testing:
- the argument text is real and human-written, from **IBM ArgQ-30k**;
- the speech structure, framing, filler words and timing are generated around it, and the labels come from transparent rubrics;
- test topics are never seen in training.

```bash
make corpus     # downloads IBM ArgQ-30k and builds ml/data/corpus (12,500 speeches)
make train      # ≈1 h on a laptop CPU
make evaluate
```

Results on the 1,500 held-out test speeches, about topics the model never saw:

| | SpeechForgeNet | Baseline |
| --- | --- | --- |
| Filler words, word-level F1 | **0.910** | 0.818 (filler word list) |
| Sentence roles, macro-F1 | **0.915** | – |
| Pacing score, mean abs. error (0–100) | **2.0** | 14.5 (predict the mean) |
| Structure score, mean abs. error (0–100) | **7.0** | 17.2 (predict the mean) |
| CPU inference, p50 | 13 ms | |

**Sentence roles on natural speech.** The test split comes from the same generator as the training data, so it overstates accuracy. `ml/eval/` holds hand-written speeches that don't use the corpus templates. On the **holdout** set, which was never used for tuning, the model gets **58%** of sentence roles right (macro-F1 0.55). The first model got 30%, because only claims were natural text in its training data and it learned to call any natural sentence a claim. Theses, rebuttals and signposted conclusions are now usually right. Evidence and reasoning are still often mistaken for claims. Filler detection holds up on these speeches.

Details, baselines and limitations: [ml/artifacts/MODEL_CARD.md](ml/artifacts/MODEL_CARD.md) · corpus stats: [ml/data/CORPUS_STATS.md](ml/data/CORPUS_STATS.md).

## Project layout

| Path | What |
| --- | --- |
| `ml/` | `speechforge_ml`: corpus builder, tokenizer, SpeechForgeNet, training, evaluation, inference. The trained weights are in `ml/artifacts/`. |
| `backend/` | FastAPI: auth, the `/ws/live` pipeline, transcription providers, scoring, the debate agent, Alembic migrations |
| `frontend/` | React 19 + TypeScript + Vite + Tailwind: practice, results, debates, history |
| `infra/terraform/` | AWS: VPC, ECS Fargate, RDS PostgreSQL, ALB, S3 + CloudFront, Secrets Manager |
| `scripts/` | `deploy.sh` / `deploy.ps1`, latency benchmark, fixture generator |
| `.github/workflows/` | CI (tests on PostgreSQL, builds, Docker smoke test, Terraform validate) and a manual deploy |

## Tests

```bash
pytest ml/tests backend/tests          # SQLite by default
SPEECHFORGE_TEST_DATABASE_URL=postgresql+asyncpg://user:pass@localhost/db pytest backend/tests
cd frontend && npm run lint && npm run typecheck && npm test
```

The backend suite covers:
- auth;
- scoring;
- the live WebSocket end to end, including fallback and cancel;
- the Wispr client against a fake server;
- the debate agent's tool loop against a fake OpenAI client;
- the Alembic migration on PostgreSQL.

## Deploy to AWS

```bash
export OPENAI_API_KEY=... WISPR_API_KEY=...   # optional
./scripts/deploy.sh                          # or .\scripts\deploy.ps1
```

The script creates ECR and the secrets, builds and pushes the API image, applies Terraform, uploads the frontend to S3 and prints the CloudFront URL.
- **Cost:** about $85/month at on-demand prices.
- **Teardown:** `terraform -chdir=infra/terraform destroy`.
- **More:** prerequisites, costs, GitHub Actions deploys via OIDC and troubleshooting are in [docs/deployment.md](docs/deployment.md).

## Limitations

- **Semi-synthetic training data.** The arguments are real, but the speech structure, fillers and timing are generated. The pacing and structure heads therefore learn a rubric, not human judges' opinions, so treat the scores as consistent coaching signals, not ground truth.
- **Sentence roles are right about 58% of the time on natural speech.** The structure feedback that depends on them, such as "unsupported claim", is a hint, not a verdict. The most effective next step would be a corpus of real speeches annotated by people.
- **Wispr Flow integration is unverified.** It follows Wispr's published API, whose docs disagree with themselves on one message format, and it has not been run against a live key. Wispr's dictation cleanup may also remove "um"/"uh" before scoring sees them. For filler-accurate transcripts, use `TRANSCRIBER=openai`, which is prompted to transcribe verbatim.
- **What "under 2 s" covers.** It means stop → feedback. The provider's share of that depends on the provider and the network.
- **Infrastructure checks are partial.** Terraform is checked with `fmt` and `validate` in CI, but this repo hasn't been applied to an AWS account yet.

## Credits

Argument texts come from **IBM Debater® ArgQ-30k** ([dataset](https://huggingface.co/datasets/ibm-research/argument_quality_ranking_30k), CC BY 3.0): Gretz et al., *A Large-scale Dataset for Argument Quality Ranking: Construction and Analysis*, AAAI 2020.
