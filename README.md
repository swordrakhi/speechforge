# SpeechForge

An AI public-speaking coach. Give a speech into your microphone and get scored feedback on pacing, filler words and argument structure within two seconds of stopping, or practise against an AI debate opponent.

![SpeechForge landing page](docs/screenshots/landing.png)

## Highlights

- **Live practice:** audio streams over a WebSocket while you talk, with a level meter, live pace and a partial transcript.
- **Scored feedback:** an overall score plus pacing, fillers and structure, with fillers highlighted, each sentence labelled by role (thesis, claim, evidence and so on), unsupported claims flagged, and ranked coaching tips.
- **Mock debates:** pick a motion, side and difficulty. An OpenAI-powered opponent finds your weakest claim and rebuts it round by round, then a judge scores the debate.
- **History:** score trends, averages and your most common fillers.
- **Works without API keys:** a mock transcriber, text and upload modes, and an offline debate opponent.

## Overview

The browser records 16 kHz audio and sends one-second frames to a FastAPI backend over `/ws/live`. The backend forwards audio to the transcription provider as you speak (Wispr Flow, OpenAI realtime, or a mock), tracks pauses and pace, and on stop scores the transcript with **SpeechForgeNet**, a 4.3M-parameter multi-task PyTorch Transformer that runs on CPU in about 10–30 ms. If the live provider fails, the buffered audio is retried once through OpenAI file transcription.

SpeechForgeNet was trained on 10,000 semi-synthetic speeches built around real arguments from IBM ArgQ-30k. On held-out topics it reaches 0.91 F1 for filler detection and 0.915 macro-F1 for sentence roles. On hand-written natural speeches, sentence-role accuracy drops to about 58%, so treat structure feedback as a hint. See [ml/artifacts/MODEL_CARD.md](ml/artifacts/MODEL_CARD.md) for details and limitations, and [docs/architecture.md](docs/architecture.md) for the full design.

## Usage

```bash
cp .env.example .env     # optional: add WISPR_API_KEY / OPENAI_API_KEY and set TRANSCRIBER
docker compose up --build
```

Open http://localhost:8080 for the landing page, or http://localhost:8080/app for the app. Create an account and try **Practice → Paste a transcript**, or record with a real transcriber configured. Browsers only allow the microphone on `https://` or `localhost`.

![Feedback for a pasted practice speech: overall score, pacing, filler words, structure, coaching tips and the annotated transcript](docs/screenshots/feedback.png)

## Installation

Requirements: Docker with Compose. Without Docker you need Python 3.11+, Node.js 24 and (optionally) PostgreSQL 17.

### Without Docker

```bash
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
make install                                             # CPU torch, ml + backend (editable), frontend deps
cd backend && DATABASE_URL=sqlite+aiosqlite:///./dev.db AUTO_CREATE_TABLES=true uvicorn app.main:app --reload
cd frontend && npm run dev                               # http://localhost:5173/app/ (proxies /api and /ws to :8000)
```

### Configuration

| Variable | Purpose |
| --- | --- |
| `TRANSCRIBER` | `wispr`, `openai` (verbatim, keeps fillers) or `mock` (default) |
| `TRANSCRIBER_FALLBACK` | File transcriber used if the live one fails (`openai` or `none`) |
| `WISPR_API_KEY` | Wispr Flow API key |
| `OPENAI_API_KEY` | Enables the OpenAI debate agent, judge and transcription |
| `OPENAI_DEBATE_MODEL` | Debate and judge model |
| `JWT_SECRET` | Token signing key; required (32+ characters) when `ENVIRONMENT=prod` |

See [`.env.example`](.env.example) for the rest.

### Tests

```bash
pytest ml/tests backend/tests
cd frontend && npm run lint && npm run typecheck && npm test
```

### Training the model

```bash
make corpus     # downloads IBM ArgQ-30k and builds ml/data/corpus
make train      # about 1 hour on a laptop CPU
make evaluate
```

### Deploying to AWS

`./scripts/deploy.sh` (or `.\scripts\deploy.ps1`) creates ECR and secrets, pushes the API image, applies Terraform, uploads the frontend to S3 and prints the CloudFront URL. See [docs/deployment.md](docs/deployment.md). The Terraform has been validated in CI but not yet applied to an AWS account.

## Tech stack

- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS, React Router, Vitest
- **Backend:** FastAPI, SQLAlchemy (async), Alembic, PostgreSQL, WebSockets, JWT auth
- **ML:** PyTorch (SpeechForgeNet), NumPy
- **AI services:** Wispr Flow and OpenAI for transcription; OpenAI for the debate agent and judge
- **Infrastructure:** Docker Compose, nginx, Terraform on AWS (ECS Fargate, RDS, ALB, S3, CloudFront, Secrets Manager), GitHub Actions

## Project layout

| Path | Contents |
| --- | --- |
| `ml/` | Corpus builder, SpeechForgeNet, training, evaluation, inference, trained weights |
| `backend/` | FastAPI app: auth, live pipeline, transcription providers, scoring, debate agent, migrations |
| `frontend/` | React app and landing page |
| `infra/terraform/` | AWS infrastructure |
| `scripts/` | Deploy scripts, latency benchmark, fixture generator |

## Author and credits

Built by [swordrakhi](https://github.com/swordrakhi). Argument texts come from [IBM Debater ArgQ-30k](https://huggingface.co/datasets/ibm-research/argument_quality_ranking_30k) (CC BY 3.0): Gretz et al., *A Large-scale Dataset for Argument Quality Ranking: Construction and Analysis*, AAAI 2020.
