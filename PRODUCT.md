# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

**Primary: debate and speech students.** These are high school and college students preparing for debate rounds, speech class or competitions. They come to SpeechForge to rehearse:
- deliver a speech and see exactly what to fix;
- spar against an AI opponent before a real round;
- come back and do it again.

**Secondary: recruiters and admissions readers.** SpeechForge is also the author's portfolio piece. These visitors judge the engineering behind it: the trained PyTorch model, the real-time speech pipeline and the AWS deployment. The public landing page has to impress them.

## Product Purpose

SpeechForge is an AI public-speaking coach. A student speaks, or pastes or uploads a speech. Within moments of stopping, they get scored feedback on three things:
- **pacing**: words per minute, pauses, rhythm;
- **filler words**: um, uh, discourse "like", repetitions, false starts;
- **argument structure**: thesis, claims, evidence, rebuttal and conclusion, including claims with no support.

In mock debates, an AI opponent called Forge rebuts the student round by round. A judge then delivers a verdict.

**Success:**
- Students practice regularly, and their scores rise across sessions.
- The product, and its landing page, convince recruiters that the engineering is real and well made.

## Positioning

These facts come from the repository and its measured results:
- **Its own grading model.** SpeechForgeNet is a multi-task PyTorch model trained for this job, not a general chatbot prompt. It tags fillers word by word, labels each sentence's role in the argument, and scores pacing from the timing of the actual audio.
- **Feedback right after the speaker stops.** Audio streams to the transcriber while the student talks. Scoring takes about 12–18 ms measured end to end with the mock transcriber. The goal is under 2 seconds once a real transcriber's round trip is included.
- **An opponent that has read the student's speech.** Before every rebuttal, Forge runs the student's speech through SpeechForge's own model. It then attacks what was actually said, usually the weakest or unsupported claim.
- **Works without API keys.** A mock transcriber, text and upload modes, and an offline sparring partner keep the whole flow usable without OpenAI or Wispr Flow keys.

## Operating Context

- **Students** practice on a laptop with a microphone, at home or at school, in the days before a round, a class presentation or a competition. They run the same speech several times, spar a few rounds against Forge, and check their history to see whether they're improving.
- **Recruiters** arrive from a portfolio link, a resume or the GitHub repository. They spend a few minutes judging whether the work is real. The README, architecture docs, model card and CI are where they look.
- **Recruiters** may open the landing page on a phone from LinkedIn or email, so 3D and scroll effects must degrade gracefully on mobile.

## Capabilities and Constraints

- **Surfaces** (React + TypeScript SPA, FastAPI, PostgreSQL):
  - sign in and register;
  - home;
  - **Practice**, with three modes: speak, paste a transcript, upload a WAV;
  - session results;
  - debate setup: motion, side, difficulty and rounds;
  - debate room;
  - history: score trends, averages, most common fillers, past sessions.
- **Live practice** shows a level meter, live pace and a partial transcript while the student talks. Feedback includes:
  - an overall score plus pacing, fillers and structure;
  - fillers highlighted in the transcript;
  - a role for each sentence, with unsupported claims flagged;
  - ranked coaching tips;
  - a latency figure.
- **Debates** use 16 built-in motions, three difficulty levels and opening, rebuttal and closing rounds. Forge's replies stream in and can be read aloud. A judge gives a structured verdict at the end.
- **Constraints:**
  - The microphone only works on HTTPS or localhost.
  - Sessions are capped at 10 minutes.
  - Raw audio is never stored, only transcripts and scores.
  - English only.
- **Transcription:** Wispr Flow is the primary provider, OpenAI is the alternative and fallback, and a mock covers development. The Wispr integration has not been run against a live key. Wispr's dictation cleanup may remove "um" and "uh" before scoring sees them.
- **Model precision:** sentence-role labels are correct about 58% of the time on hand-written natural speeches. Structure feedback that depends on them, such as "unsupported claim", must read as a hint, not a verdict.
- **Terminology:** session, feedback, pacing, fillers, structure, sentence role, unsupported claim, motion, side, round, verdict, Forge.
- **Open decisions:**
  - The public landing page for recruiters does not exist yet. The app currently opens on sign-in.
  - AWS infrastructure is written in Terraform but not deployed, so there is no public URL yet.

## Brand Commitments

- **Name:** SpeechForge. The debate opponent is **Forge**, sharp but fair.
- **Existing assets:** `frontend/src/components/Logo.tsx` and `frontend/public/favicon.svg`.
- **Voice:** talk like a sharp debate coach who is on the speaker's side.
  - Be direct and specific, with no sugar-coating.
  - Lead with the one thing to fix most, say exactly how to fix it, then briefly note what worked.
  - Keep copy short, punchy and confident.
  - Never corporate, never condescending.
- **Feel:** bold, energetic, premium. A high-end product launch, not a study tool or generic SaaS.
  - The landing page is the showpiece: scroll-driven storytelling, a 3D hero object (a microphone or sound wave), oversized type, a strong single-hue color theme. It should prove the frontend craft the same way the model card proves the ML.
  - Practice, results and the debate room stay calm and focused: subtle motion only (record button pulse, live waveform), nothing that distracts mid-speech or competes with the mic for performance.
  - Respect reduced-motion settings.

## Evidence on Hand

- **Model results:** `ml/artifacts/MODEL_CARD.md` and `ml/artifacts/metrics.json`.
  - Filler F1 0.910, against 0.818 for a filler-word list.
  - Pacing MAE 2.0 and structure MAE 7.0, on a 0–100 scale.
  - Typical inference time 13 ms on CPU.
  - Sentence-role macro-F1 0.915 on the generated test split, but 58% accuracy on hand-written holdout speeches.
- **Latency benchmark:** stop to feedback took 11.8 ms typically and 17.6 ms at worst, over 12 sessions with the mock transcriber (see `README.md`).
- **Architecture and deployment:** `docs/architecture.md` (diagrams of the pipeline, model and debate agent) and `docs/deployment.md` (AWS architecture, about $85/month).
- **Source and CI:** github.com/swordrakhi/speechforge, with passing CI for ML, the backend on PostgreSQL, the frontend, Docker and Terraform.
- **Absent, so do not fabricate:**
  - real users, usage numbers, testimonials or quotes;
  - a live deployment URL;
  - pricing;
  - committed screenshots;
  - any measured latency for Wispr or OpenAI transcription.

## Product Principles

1. **Coach, don't just grade.** Every result leads with the single most important fix and exactly how to make it, then briefly what worked.
2. **Repetition is the product.** Starting another attempt should be fast, and progress across sessions should be easy to see, because rising scores are what success means.
3. **On the student's side, never soft.** Be direct, specific and brief. Forge pushes hard but argues fairly.
4. **Honest numbers only.** Show real, measured figures. Present uncertain signals, such as sentence roles, as hints. Never claim more accuracy or speed than has been measured.
5. **The work is the proof.** For recruiters, real artifacts beat adjectives: a working demo, the model card, measured latency and the architecture.
