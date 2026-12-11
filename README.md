# SpeechForge

An AI public-speaking coach. You give a speech, SpeechForge transcribes it live and returns scored feedback on **pacing**, **filler words** and **argument structure** within two seconds of when you stop speaking. In **mock debates**, an OpenAI-powered opponent rebuts you.

> Work in progress. Full documentation lands with the final commit.

## Layout

| Path | What |
| --- | --- |
| `ml/` | `speechforge_ml`: corpus builder, PyTorch model, training/eval |
| `backend/` | FastAPI service: live WebSocket pipeline, scoring, debate agent, PostgreSQL |
| `frontend/` | React + TypeScript (Vite) client |
| `infra/terraform/` | AWS stack: ECS Fargate, RDS PostgreSQL, ALB, CloudFront |
| `scripts/` | deploy and latency-benchmark tooling |
