"""celkit sound: one effect per event, each peak on its impact frame, about 8 per 10 seconds,
all under the voice. Sounds come from, in order: a file named on the event itself, the user's (or a
generated) sound effects pack sorted by file name, then plain whoosh, sting, hit and chime sounds
synthesised in code. An optional music bed sits under everything.
"""
from __future__ import annotations

import math
import os
import subprocess
import wave

import numpy as np

SR = 48000
KINDS = {
    "whoosh": ("whoosh", "swoosh", "swish", "whip", "woosh", "swipe", "transition"),
    "sting": ("sting", "stinger", "shock", "dun", "orchestra", "brass", "drama", "gasp"),
    "hit": ("hit", "impact", "punch", "thud", "slam", "bang", "boom", "knock", "smack"),
    "chime": ("chime", "ding", "bell", "sparkle", "shine", "reveal", "twinkle", "magic", "glint"),
    "pop": ("pop", "bubble", "click", "blip"),
    "coin": ("coin", "cash", "money", "jingle"),
}


AUDIO_EXT = (".wav", ".mp3", ".ogg", ".flac", ".m4a", ".aac", ".opus")


def is_file_kind(kind) -> bool:
    """An event can name its own sound file instead of a kind: ("w:coin", "sfx/coin-clink.mp3")."""
    return isinstance(kind, str) and os.path.splitext(kind)[1].lower() in AUDIO_EXT


def decode(path: str, sr: int = SR) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def classify(pack_dir: str):
    """{kind: [files]} by file name. Files that match nothing go under 'other'."""
    out = {}
    for root, _, files in os.walk(pack_dir):
        for f in sorted(files):
            if not f.lower().endswith((".wav", ".mp3", ".ogg", ".flac", ".m4a", ".aif", ".aiff")):
                continue
            name = f.lower()
            kind = next((k for k, keys in KINDS.items() if any(key in name for key in keys)), "other")
            out.setdefault(kind, []).append(os.path.join(root, f))
    return out


def peak_time(x: np.ndarray, sr: int = SR) -> float:
    env = np.convolve(np.abs(x), np.ones(int(sr * 0.01)) / (sr * 0.01), mode="same")
    return float(np.argmax(env)) / sr


# ---------------------------------------------------------------- plain synthesised effects
def synth(kind: str, seed: int = 0, sr: int = SR) -> np.ndarray:
    r = np.random.default_rng(seed)
    if kind == "whoosh":
        n = int(sr * 0.42)
        t = np.linspace(0, 1, n)
        noise = r.standard_normal(n)
        y = np.zeros(n)
        a = 0.0
        for i in range(n):
            c = 0.02 + 0.25 * math.sin(math.pi * t[i])
            a += c * (noise[i] - a)
            y[i] = a
        return (y * np.sin(np.pi * t) ** 1.5 * 1.4).astype(np.float32)
    if kind == "hit":
        n = int(sr * 0.35)
        t = np.arange(n) / sr
        y = np.sin(2 * np.pi * (95 * t - 60 * t * t)) * np.exp(-t * 14) + r.standard_normal(n) * np.exp(-t * 60) * 0.5
        return (y * 0.9).astype(np.float32)
    if kind == "sting":
        n = int(sr * 0.9)
        t = np.arange(n) / sr
        y = sum(((2 * ((f * t) % 1) - 1) * 0.25) for f in (233.1, 277.2, 349.2, 466.2))
        return (y * np.exp(-t * 3.2) * np.minimum(1, t * 80)).astype(np.float32)
    if kind == "chime":
        n = int(sr * 1.1)
        t = np.arange(n) / sr
        y = sum(np.sin(2 * np.pi * f * t) * a * np.exp(-t * d) for f, a, d in ((1568, 0.5, 4), (2349, 0.3, 6), (3136, 0.2, 9)))
        return (y * np.minimum(1, t * 400)).astype(np.float32)
    if kind == "pop":
        n = int(sr * 0.12)
        t = np.arange(n) / sr
        return (np.sin(2 * np.pi * (600 + 2400 * t) * t) * np.exp(-t * 40)).astype(np.float32)
    return synth("hit", seed, sr)


def place(events, pack=None, synthesize: bool = False, seed: int = 0):
    """events: [(impact_seconds, kind)]. Returns [(start_seconds, samples, kind, impact)] with each
    sample's loudest moment on its impact time. Files rotate so the same sound never plays twice in a row."""
    used = {}
    out = []
    for t, kind in sorted(events):
        if is_file_kind(kind):
            if not os.path.exists(kind):
                raise FileNotFoundError(f"sound effect file not found: {kind}")
            x = decode(kind)
            out.append((max(0.0, t - peak_time(x)), x, os.path.splitext(os.path.basename(kind))[0], t))
            continue
        files = (pack or {}).get(kind) or []
        if files:
            k = used.get(kind, 0)
            used[kind] = k + 1
            x = decode(files[k % len(files)])
        elif synthesize:
            x = synth(kind, seed + len(out))
        else:
            continue
        out.append((max(0.0, t - peak_time(x)), x, kind, t))
    return out


def density(events, total: float):
    """Effects per 10 seconds."""
    return 10.0 * len(events) / max(total, 1e-6)


def _bed(path: str, n: int, total: float) -> np.ndarray:
    """The music track looped to cover the video, faded in over 0.5 s and out over the last 1.5 s."""
    m = decode(path)
    if not len(m):
        return np.zeros(n, dtype=np.float32)
    m = np.tile(m, int(math.ceil(n / len(m))))[:n]
    m = m / (np.max(np.abs(m)) or 1.0) * 0.5
    fade_in, fade_out, end = int(0.5 * SR), int(1.5 * SR), min(n, int(total * SR))
    m[:fade_in] *= np.linspace(0, 1, min(fade_in, n), dtype=np.float32)
    m[max(0, end - fade_out):end] *= np.linspace(1, 0, end - max(0, end - fade_out), dtype=np.float32)
    m[end:] = 0
    return m.astype(np.float32)


def mix(total: float, placed, voice: str | None = None, out_wav: str = "mix.wav", sfx_db: float = -9.0,
        music: str | None = None, music_db: float = -18.0):
    """Voice on top; effects about 9 dB under the voice's loud parts, ducked a further 4 dB while it talks;
    an optional music bed about 18 dB under the voice, ducked a further 8 dB while it talks."""
    n = int(total * SR) + SR
    bus = np.zeros(n, dtype=np.float32)
    for start, x, kind, t in placed:
        i = int(start * SR)
        seg = x[: max(0, n - i)]
        pk = np.max(np.abs(seg)) or 1.0
        bus[i:i + len(seg)] += seg / pk * 0.5
    bed = _bed(music, n, total) if music else np.zeros(n, dtype=np.float32)
    if voice:
        v = decode(voice)[:n]
        v = np.pad(v, (0, n - len(v)))
        loud = np.percentile(np.abs(v[np.abs(v) > 1e-4]), 95) if np.any(np.abs(v) > 1e-4) else 0.3
        win = int(SR * 0.08)
        env = np.convolve(np.abs(v), np.ones(win) / win, mode="same")
        talking = np.clip(env / (loud * 0.25 + 1e-6), 0, 1)
        duck = 10 ** (-4 * talking / 20)
        bus = bus * duck * loud * 2 * 10 ** (sfx_db / 20) / 0.5
        bed = bed * 10 ** (-8 * talking / 20) * loud * 2 * 10 ** (music_db / 20) / 0.5
        out = v + bus + bed
    else:
        out = bus * 10 ** (sfx_db / 20) * 1.6 + bed * 10 ** (music_db / 20) * 1.6
    pk = np.max(np.abs(out)) or 1.0
    if pk > 0.98:
        out = out / pk * 0.98
    out = out[: int(total * SR)]
    pcm = (np.clip(out, -1, 1) * 32767).astype(np.int16)
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return out_wav
