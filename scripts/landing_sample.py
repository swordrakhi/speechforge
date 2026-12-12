"""Generate the landing page's sample session and Forge exchange from the real code.

    python scripts/landing_sample.py

1. Voices SPEECH with the built-in Windows speech synthesizer (16 kHz mono WAV, gitignored).
2. Runs the audio through the backend's EnergyVAD, exactly as /ws/live does, and scores the
   script with the trained SpeechForgeNet (ml/artifacts).
3. Hands that turn to Forge's offline sparring partner, which calls analyze_user_argument and
   composes its rebuttal without any API key.

Writes frontend/src/landing/data/sample.json. Nothing in that file is written by hand: rerun
this script after retraining the model to refresh it.
"""

from __future__ import annotations

import json
import subprocess
import sys
import wave
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.audio.vad import EnergyVAD  # noqa: E402
from app.debate.agent import DebateContext, OfflineDebateAgent, TurnRecord, analyze_user_argument  # noqa: E402
from app.scoring.engine import ScoringEngine  # noqa: E402

MOTION = "We should ban smartphones in schools"
SIDE = "proposition"
RATE = 2  # Windows SAPI speaking rate, -10..10; a little quick, like a nervous first run
# A '|' marks a 700 ms pause.
SPEECH = (
    "Um, today I'm going to argue that we should ban smartphones in schools. | "
    "First, phones destroy focus in class. "
    "According to a study from the London School of Economics, test scores rose by six percent "
    "after schools banned phones. | "
    "Second, uh, phones make bullying, like, way worse at school. | "
    "Some people say students need phones for emergencies, but, you know, every school office "
    "already has a phone. | "
    "So, um, in conclusion, banning smartphones gives students back their attention and their peace of mind."
)
WAV = ROOT / "scripts" / "fixtures" / "landing_sample.wav"
OUT = ROOT / "frontend" / "src" / "landing" / "data" / "sample.json"


def synthesize(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    parts = [p.strip().replace("'", "''") for p in SPEECH.split("|")]
    appends = "\n".join(
        f"$p.AppendText('{p}')" + ("\n$p.AppendBreak([TimeSpan]::FromMilliseconds(700))" if i < len(parts) - 1 else "")
        for i, p in enumerate(parts)
        if p
    )
    ps = f"""
Add-Type -AssemblyName System.Speech
$f = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$p = New-Object System.Speech.Synthesis.PromptBuilder
{appends}
$s.Rate = {RATE}
$s.SetOutputToWaveFile('{path}', $f)
$s.Speak($p)
$s.SetOutputToNull()
$s.Dispose()
"""
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)


def main() -> None:
    if not WAV.exists():
        synthesize(WAV)
    with wave.open(str(WAV), "rb") as w:
        assert w.getframerate() == 16000 and w.getnchannels() == 1 and w.getsampwidth() == 2
        pcm = w.readframes(w.getnframes())

    vad = EnergyVAD()
    for i in range(0, len(pcm), 32000):  # 1 s chunks, as the browser streams them
        vad.feed(pcm[i : i + 32000])
    duration = len(pcm) / 32000
    transcript = " ".join(SPEECH.replace("|", " ").split())

    engine = ScoringEngine.load(ROOT / "ml" / "artifacts")
    engine.score("Warm up the model.", duration_s=2.0)
    fb = engine.score(transcript, segments=vad.segments(), duration_s=duration, transcriber="mock")

    ctx = DebateContext(motion=MOTION, user_side=SIDE, difficulty="medium", rounds=3)
    ctx.turns.append(TurnRecord(speaker="user", round=1, text=transcript, feedback=fb))
    analysis = analyze_user_argument(ctx)
    rebuttal = OfflineDebateAgent().compose(ctx)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "generator": "scripts/landing_sample.py",
        "motion": MOTION,
        "user_side": SIDE,
        "audio": {"source": "Windows speech synthesizer", "rate": RATE, "duration_s": round(duration, 2)},
        "feedback": fb.model_dump(mode="json"),
        "forge": {"agent": OfflineDebateAgent.name, "round": ctx.round_name, "analysis": analysis, "rebuttal": rebuttal},
    }
    OUT.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    p, f, s = fb.pacing, fb.fillers, fb.structure
    print(f"{duration:.1f} s, {fb.n_words} words, overall {fb.overall}")
    print(f"pacing {p.score} ({p.wpm} wpm, {p.verdict}, estimated={p.estimated}); fillers {f.score} ({f.count}: {f.by_word})")
    print(f"structure {s.score}; missing {s.missing}")
    for sent in s.sentences:
        print(f"  {sent.role:<11} {sent.confidence:.2f} supported={sent.supported}  {sent.text[:70]}")
    print("tips:", [t.message for t in fb.tips])
    print("rebuttal:", rebuttal)


if __name__ == "__main__":
    main()
