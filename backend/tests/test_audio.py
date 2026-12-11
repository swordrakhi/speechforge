import io
import wave

import numpy as np
import pytest

from app.audio.pcm import CHUNK_BYTES, SAMPLE_RATE, pcm_to_wav, resample, rms, wav_to_pcm16k
from app.audio.vad import EnergyVAD


def synth_speech(pattern, rate=SAMPLE_RATE, seed=0) -> bytes:
    """pattern: list of (seconds, is_speech). Speech = syllable-like amplitude-modulated tone + noise."""
    rng = np.random.default_rng(seed)
    parts = []
    for seconds, speech in pattern:
        n = int(seconds * rate)
        t = np.arange(n) / rate
        if speech:
            env = 0.5 + 0.5 * np.sin(2 * np.pi * 4.0 * t) ** 2  # ~4 syllables/s
            x = 0.25 * env * np.sin(2 * np.pi * 180 * t) + 0.02 * rng.standard_normal(n)
        else:
            x = 0.001 * rng.standard_normal(n)
        parts.append(x)
    x = np.concatenate(parts)
    return (np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()


def test_wav_roundtrip_and_resample():
    pcm = synth_speech([(1.0, True)])
    assert wav_to_pcm16k(pcm_to_wav(pcm)) == pcm
    up = resample(pcm, 16_000, 24_000)
    assert len(up) == int(len(pcm) * 1.5)
    assert 0.05 < rms(pcm) < 0.5


def test_wav_decoder_handles_stereo_44k():
    rate = 44_100
    t = np.arange(rate) / rate
    mono = (0.3 * np.sin(2 * np.pi * 220 * t) * 32767).astype("<i2")
    stereo = np.stack([mono, mono], axis=1).tobytes()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(stereo)
    pcm = wav_to_pcm16k(buf.getvalue())
    assert abs(len(pcm) - CHUNK_BYTES) <= 4


def test_vad_finds_speech_segments_streaming():
    pattern = [(0.5, False), (2.0, True), (1.0, False), (1.5, True), (0.6, False), (2.0, True), (0.4, False)]
    pcm = synth_speech(pattern)
    vad = EnergyVAD()
    for i in range(0, len(pcm), CHUNK_BYTES):  # feed in 1 s chunks like the live socket
        vad.feed(pcm[i : i + CHUNK_BYTES])
    segs = vad.segments()
    assert len(segs) == 3
    expected = [(0.5, 2.5), (3.5, 5.0), (5.6, 7.6)]
    for (s, e), (es, ee) in zip(segs, expected, strict=True):
        assert s == pytest.approx(es, abs=0.1)
        assert e == pytest.approx(ee, abs=0.25)
    assert vad.ends_in_silence()
    assert 0.6 < vad.speech_ratio() < 0.9


def test_vad_live_wpm_estimate_is_plausible():
    pcm = synth_speech([(10.0, True)])
    vad = EnergyVAD()
    for i in range(0, len(pcm), CHUNK_BYTES):
        vad.feed(pcm[i : i + CHUNK_BYTES])
    wpm = vad.estimate_wpm()
    # 8 energy peaks/s (sin^2 at 4 Hz) -> ~330 "WPM"; we only check it is finite and positive
    assert wpm is not None and 50 < wpm < 600
    assert vad.level > 0.3
