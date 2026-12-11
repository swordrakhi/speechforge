# Architecture

SpeechForge has four parts:
- a React client that captures the microphone;
- a FastAPI service that runs the live pipeline, the scoring model and the debate agent;
- PostgreSQL for history;
- `speechforge_ml`, a Python package shared by training and the API. It holds the PyTorch model and its feature code, so the features are computed identically in both places.

```mermaid
flowchart LR
    subgraph Browser
        UI[React app] -->|AudioWorklet<br/>16 kHz PCM16, 1 s frames| WS1(("WS /ws/live"))
        UI --> WS2(("WS /ws/debate/{id}"))
        UI -->|REST /api/*| API
    end
    subgraph Backend["FastAPI (uvicorn)"]
        WS1 --> LS[LiveSession]
        WS2 --> DR[Debate room]
        DR --> LS
        LS --> VAD[Energy VAD<br/>segments, live WPM]
        LS --> TR{Transcriber}
        TR -->|primary| WF[Wispr Flow<br/>WebSocket]
        TR -->|alt / fallback| OA[OpenAI realtime /<br/>file transcription]
        LS --> SC[ScoringEngine<br/>SpeechForgeNet]
        DR --> AG[Debate agent<br/>OpenAI Responses API + tools]
        AG -->|analyze_user_argument| SC
        API[REST routers] --> SC
    end
    LS -. after reply .-> DB[(PostgreSQL)]
    DR --> DB
    API --> DB
```

## Live practice pipeline

```mermaid
sequenceDiagram
    participant B as Browser
    participant S as /ws/live
    participant T as Transcriber (Wispr)
    participant M as SpeechForgeNet
    participant D as PostgreSQL
    B->>S: start {topic}
    S->>T: auth + context (topic keywords)
    S-->>B: ready {sample_rate 16000, chunk_bytes 32000}
    loop every second while speaking
        B->>S: 1 s PCM16 frame
        S->>T: append (base64 WAV packet)
        S-->>B: metrics {level, speaking, est_wpm}
        T-->>S: partial text
        S-->>B: partial
    end
    B->>S: stop
    Note over S: stop timer starts
    S->>T: commit
    T-->>S: final transcript
    S->>M: transcript + VAD segments (thread pool)
    M-->>S: fillers, sentence roles, pacing and structure scores
    S-->>B: feedback {latency_ms: transcription, scoring, total}
    Note over S: stop timer ends
    S-)D: save session + feedback (background task)
```

### Where the two seconds go

The budget runs from the moment the user presses **Stop** to the moment feedback arrives. Three things keep it short:

1. **Transcribe while the user talks.** Audio streams to the provider every second, so at Stop only the final packet and the commit are left.
   - Wispr Flow gets a warm-up call at start-up and a keep-warm ping every 4 minutes.
   - The OpenAI realtime client commits a segment every ≥6 s at a pause, so only the last few seconds are still pending at Stop.
2. **Score fast.** SpeechForgeNet has 4.3M parameters. It runs on CPU in about 10–30 ms per speech, in a thread pool with a fixed number of torch threads so it never blocks the event loop.
3. **Never wait on the database.** Feedback goes out first, and the session row is written by a background task afterwards.

`scripts/bench_latency.py` measures this end to end from the client. With the mock transcriber, stop→feedback is tens of milliseconds, which is network, VAD, model and serialisation. With a real provider, the provider's commit round trip dominates. That figure has to be measured with real keys (`--speed 1`).

### Failure handling

- The server keeps all audio of a session in memory, at most 10 minutes or about 19 MB.
- If the live provider fails mid-stream or at commit, the buffered audio is sent once to the fallback file transcriber (OpenAI `gpt-transcribe`), and the feedback is labelled `(fallback)`.
- If nothing can transcribe, the client gets a clear error. It never gets a silent empty score.
- A 10-minute limit stops recording server-side with a warning.

## SpeechForgeNet

A multi-task PyTorch model in `ml/speechforge_ml/model.py`:

```
tokens + 7 lexical cues -> word Transformer (4 layers, d=192, 4 heads)
   ├─ per-token head        -> filler / disfluency tag (um, like, repetitions, false starts)
   ├─ mean-pool by sentence -> sentence Transformer (2 layers) -> role
   │                           (thesis, claim, evidence, reasoning, rebuttal, transition, conclusion, other)
   └─ attention pool + 12 prosody features -> pacing score, structure score (0-100)
```

- **Lexical cues** (`lexical.py`) mark repeated spans, a dash ahead, comma and sentence boundaries, and filler-lexicon membership. They were added after error analysis showed the tagger missing repetitions and false starts. A small model trained from scratch learns copy detection slowly, and these cues lifted filler F1 from 0.73 to 0.91.
- **Prosody features** (`features.py`) cover rate, articulation rate, speech ratio, pause statistics and rhythm. Training computes them from simulated speech/silence segments. At runtime they come from the VAD segments of the real audio, using the same function. Text-only scoring estimates them from the word count and the duration.
- **Training data:** 12,500 semi-synthetic speeches (10,000 train). The argument text is real and human-written, from IBM ArgQ-30k. It forms the claims and is also embedded in evidence, reasoning, rebuttal and conclusion sentences with varied framing. That way, natural-sounding wording doesn't give away the role, which was the first model's failure. The structure, fillers and timing are generated programmatically, and the labels come from transparent rubrics.
- **Hand-written check:** `ml/eval/` holds hand-labelled speeches written without the templates. On the holdout set, sentence-role accuracy is 58%, against 91% on the generated test split. Splits are topic-disjoint, so the test topics are never seen in training. See [`ml/data/CORPUS_STATS.md`](../ml/data/CORPUS_STATS.md) and [`ml/artifacts/MODEL_CARD.md`](../ml/artifacts/MODEL_CARD.md) for the numbers and limitations.

The API turns model output into feedback in `backend/app/scoring/`:
- **Overall score:** 0.3 × pacing + 0.3 × fillers + 0.4 × structure.
- **Filler score:** derived from fillers per minute.
- **Unsupported claims:** claims not followed by evidence.
- **Coaching tips:** ranked "work on this" first, then "try this", then "nice work".

## Transcription providers

`TRANSCRIBER=wispr|openai|mock`. All three implement the same `TranscriptionStream` interface (`start`, `append`, `finish`).

| Provider | Live protocol | Notes |
| --- | --- | --- |
| Wispr Flow (`wispr.py`) | WebSocket: `auth` → `append` 1 s base64 WAV packets with volumes → `commit` → final `text` | Warm-up plus keep-alive. The request context carries topic keywords. Built from the public API docs, which are inconsistent about the append payload; it needs checking against a live key. Wispr's dictation output may clean away filled pauses, which would hide fillers from scoring. |
| OpenAI (`openai_rt.py`) | Realtime transcription session (`gpt-live-transcribe`), 24 kHz PCM, manual commits at pauses | Prompted to transcribe verbatim, keeping um/uh/repetitions. Also the file fallback (`gpt-transcribe`). |
| Mock (`mock.py`) | Simulated | Deterministic, for local development, tests and benchmarks. |

## Debate agent

`WS /ws/debate/{id}` runs the rounds (opening, rebuttal, closing). On each round:
1. The user speaks, through the same live pipeline, or types.
2. The user gets scored feedback for that turn.
3. The agent rebuts.

**Agent loop** (`backend/app/debate/agent.py`), on the OpenAI Responses API:
1. **Force the analysis tool.** The first step sets `tool_choice` to `analyze_user_argument`. That tool returns SpeechForgeNet's sentence roles for the user's latest speech: their thesis, each claim with whether evidence backed it, and what's missing. Every rebuttal therefore targets what the user actually said.
2. **Run tools.** The agent can also call `get_debate_state` (motion, sides, round, its own earlier points). Tool results are sent back as `function_call_output` items.
3. **Stream the rebuttal.** The final text is relayed to the browser delta by delta (`agent_delta`), and can be read aloud with the browser's speech synthesis.
4. **Judge.** After the last round, a structured-output call with a strict JSON schema produces the verdict: winner, scores, strengths, improvements and best moment.

**System prompt.** It sets the side, the difficulty (easy/medium/hard), the word limit and the round instructions. It also forbids invented statistics and personal attacks.

**No API key?** An offline template agent and judge use the same model analysis, so the whole flow still works.

## Data model

| Table | Holds |
| --- | --- |
| `users` | email, argon2 password hash, display name |
| `practice_sessions` | mode (practice/debate), input mode (audio/text/upload), topic, transcriber, duration, transcript |
| `feedback` | overall and per-area scores, WPM, filler count, full feedback JSON (`JSONB`), latency breakdown, model version |
| `debates` | motion, sides, difficulty, rounds, status, agent, verdict (`JSONB`) |
| `debate_turns` | ordered turns, with a link to the scored session for user turns |

Migrations live in `backend/alembic`. CI runs the test suite and the migration (up and down) against PostgreSQL 17.

## Security notes

- Passwords are hashed with argon2. Sessions use HS256 JWTs.
- WebSockets authenticate with `?token=`, because browsers can't set headers on WebSocket requests. Over HTTPS the token is encrypted in transit. Treat logs that capture full URLs accordingly.
- In production the API refuses to start with the default JWT secret.
- Secrets live in AWS Secrets Manager and never in Terraform state. The RDS master password is managed by RDS itself.
- The ALB only accepts CloudFront's origin-facing IP ranges carrying a secret header. Tasks accept traffic only from the ALB, and the database only from the tasks.
- Raw audio is never stored. Only transcripts and scores are kept.
