"""Measure stop -> feedback latency of the live pipeline, end to end over WebSocket.

Replays WAV files through WS /ws/live exactly like the browser does (1 s frames of
16 kHz PCM16) and times the gap between sending `stop` and receiving `feedback`.
That gap is the number SpeechForge promises to keep under 2 seconds.

    python scripts/bench_latency.py --fixtures scripts/fixtures --runs 3
    python scripts/bench_latency.py --base http://localhost:8080 --speed 1   # through nginx, in real time

--speed sets how fast audio is streamed (1 = real time). It doesn't change the
stop -> feedback work, but real providers (Wispr, OpenAI) should be benchmarked at
--speed 1, because they transcribe while you talk.
With TRANSCRIBER=mock the transcription step is simulated: the numbers then cover
the network, the VAD, scoring and serialisation, not a provider round trip.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import sys
import time
import uuid
from pathlib import Path

import httpx
from websockets.asyncio.client import connect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.audio.pcm import CHUNK_BYTES, wav_to_pcm16k

BUDGET_MS = 2000.0


def get_token(base: str) -> str:
    email = f"bench-{uuid.uuid4().hex[:10]}@example.com"
    r = httpx.post(f"{base}/api/auth/register",
                   json={"email": email, "password": uuid.uuid4().hex, "display_name": "Latency bench"}, timeout=30)
    r.raise_for_status()
    return r.json()["access_token"]


async def run_one(ws_url: str, wav: Path, speed: float) -> dict:
    pcm = wav_to_pcm16k(wav.read_bytes())
    sidecar = wav.with_suffix(".txt")
    start = {"type": "start", "topic": wav.stem.replace("_", " "), "language": "en"}
    if sidecar.exists():
        start["mock_transcript"] = sidecar.read_text(encoding="utf-8").strip()

    async with connect(ws_url, max_size=2**22, open_timeout=20) as ws:
        await ws.send(json.dumps(start))
        ready = json.loads(await ws.recv())
        if ready.get("type") != "ready":
            raise RuntimeError(f"expected ready, got {ready}")

        t_stream = time.perf_counter()
        for i in range(0, len(pcm), CHUNK_BYTES):
            await ws.send(pcm[i : i + CHUNK_BYTES])
            if speed > 0:
                await asyncio.sleep((CHUNK_BYTES / 32000) / speed)
            # consume metrics/partials so the server never blocks on a full socket
            while True:
                try:
                    msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=0.001))
                except TimeoutError:
                    break
                if msg.get("type") == "error":
                    raise RuntimeError(msg["message"])
        streamed_s = time.perf_counter() - t_stream

        t_stop = time.perf_counter()
        await ws.send(json.dumps({"type": "stop"}))
        while True:
            msg = json.loads(await ws.recv())
            if msg["type"] == "feedback":
                break
            if msg["type"] == "error":
                raise RuntimeError(msg["message"])
        client_ms = (time.perf_counter() - t_stop) * 1000

    fb = msg["feedback"]
    return {
        "fixture": wav.name,
        "audio_s": round(len(pcm) / 32000, 1),
        "streamed_s": round(streamed_s, 1),
        "client_ms": round(client_ms, 1),
        "server_ms": fb["latency_ms"],
        "transcriber": fb["transcriber"],
        "overall": fb["overall"],
        "words": fb["n_words"],
    }


def pct(values: list[float], q: float) -> float:
    if len(values) == 1:
        return values[0]
    return statistics.quantiles(values, n=100, method="inclusive")[int(q) - 1]


async def main_async(args: argparse.Namespace) -> int:
    fixtures = sorted(Path(args.fixtures).glob("*.wav"))
    if not fixtures:
        print(f"no .wav files in {args.fixtures} - run scripts/make_fixtures.ps1 first", file=sys.stderr)
        return 2
    token = get_token(args.base)
    ws_base = args.base.replace("https://", "wss://").replace("http://", "ws://")
    ws_url = f"{ws_base}/ws/live?token={token}"

    results = []
    for run in range(args.runs):
        for wav in fixtures:
            r = await run_one(ws_url, wav, args.speed)
            r["run"] = run + 1
            results.append(r)
            print(f"run {run + 1}  {r['fixture']:<24} audio {r['audio_s']:>5.1f}s  "
                  f"stop->feedback {r['client_ms']:>7.1f} ms  (server {r['server_ms'].get('total', 0):.1f} ms: "
                  f"transcription {r['server_ms'].get('transcription', 0):.1f}, scoring {r['server_ms'].get('scoring', 0):.1f})"
                  f"  score {r['overall']:.0f}")

    lat = [r["client_ms"] for r in results]
    summary = {
        "n": len(lat),
        "transcriber": results[0]["transcriber"],
        "speed": args.speed,
        "p50_ms": round(pct(lat, 50), 1),
        "p95_ms": round(pct(lat, 95), 1),
        "max_ms": round(max(lat), 1),
        "budget_ms": BUDGET_MS,
        "within_budget": max(lat) < BUDGET_MS,
    }
    print(f"\n{summary['n']} sessions via {summary['transcriber']}: p50 {summary['p50_ms']} ms, "
          f"p95 {summary['p95_ms']} ms, max {summary['max_ms']} ms "
          f"-> {'within' if summary['within_budget'] else 'OVER'} the {BUDGET_MS:.0f} ms budget")
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"summary": summary, "results": results}, indent=2), encoding="utf-8")
        print(f"wrote {out}")
    return 0 if summary["within_budget"] else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default="http://localhost:8000", help="API origin (backend, or nginx on :8080)")
    ap.add_argument("--fixtures", default=str(ROOT / "scripts" / "fixtures"))
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--speed", type=float, default=8.0, help="stream speed multiple; 1 = real time, 0 = as fast as possible")
    ap.add_argument("--out", default=str(ROOT / "bench-results" / "latest.json"))
    return asyncio.run(main_async(ap.parse_args(argv)))


if __name__ == "__main__":
    raise SystemExit(main())
