"""celkit timing: a time for every word, so shots, acting and captions can hang on them.

1 Voiceover + a word-times file next to it (voice.words.json) from any tool with word timestamps:
  a TTS service's alignment, ElevenLabs speech to text, Whisper run elsewhere. Aligned to the script.
2 Voiceover + Whisper (faster-whisper or openai-whisper) with word timestamps, aligned to the script.
3 Voiceover only: the script's words spread across the speech by length, using the pauses
  ffmpeg's silencedetect finds.
4 No voice: about 1.1 s per caption chunk.
"""
from __future__ import annotations

import difflib
import json
import os
import re
import subprocess

WORD = re.compile(r"\S+")


def script_words(script: str):
    return WORD.findall(" ".join(script.split()))


def duration(path: str) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    return float(json.loads(out)["format"]["duration"])


def speech_segments(path: str, noise_db: float = -34, min_silence: float = 0.22):
    """[(start, end)] of speech from ffmpeg silencedetect."""
    total = duration(path)
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", f"silencedetect=noise={noise_db}dB:d={min_silence}",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    starts = [float(m) for m in re.findall(r"silence_start: ([\d.]+)", err)]
    ends = [float(m) for m in re.findall(r"silence_end: ([\d.]+)", err)]
    segs, t = [], 0.0
    for s, e in zip(starts, ends + [total] * (len(starts) - len(ends))):
        if s - t > 0.05:
            segs.append((t, s))
        t = e
    if total - t > 0.05:
        segs.append((t, total))
    return segs or [(0.0, total)]


def by_length(words, segs):
    """Spread words over the speech segments in proportion to their length."""
    weights = [len(re.sub(r"\W", "", w)) + 2 + (3 if re.search(r"[.!?]$", w) else 1 if re.search(r"[,;:]$", w) else 0) for w in words]
    speech = sum(e - s for s, e in segs)
    per = speech / max(1, sum(weights))
    out, si, used = [], 0, 0.0
    for w, wt in zip(words, weights):
        d = wt * per
        while si < len(segs) - 1 and segs[si][0] + used + d * 0.5 > segs[si][1]:
            si, used = si + 1, 0.0
        start = segs[si][0] + used
        out.append({"word": w, "start": round(start, 3), "end": round(min(start + d, segs[si][1]), 3)})
        used += d
    return out


def whisper_words(path: str):
    """Word timestamps from faster-whisper or openai-whisper, or None if neither is installed."""
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel("base", compute_type="int8")
        segs, _ = model.transcribe(path, word_timestamps=True)
        return [{"word": w.word.strip(), "start": w.start, "end": w.end} for s in segs for w in s.words]
    except ImportError:
        pass
    try:
        import whisper
        res = whisper.load_model("base").transcribe(path, word_timestamps=True)
        return [{"word": w["word"].strip(), "start": w["start"], "end": w["end"]} for s in res["segments"] for w in s.get("words", [])]
    except ImportError:
        return None


def sidecar_words(voice: str):
    """Word times saved next to the voiceover as <name>.words.json: a list of {"word" or "text", "start",
    "end"} in seconds, or {"words": [...]} as speech-to-text services return it. Entries whose "type" is
    not "word" (spacing, audio events) are skipped. Returns (words or None, path)."""
    path = os.path.splitext(voice)[0] + ".words.json"
    if not os.path.exists(path):
        return None, path
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    items = data.get("words", []) if isinstance(data, dict) else data
    heard = []
    for w in items:
        text = str(w.get("word", w.get("text", ""))).strip()
        if text and w.get("type", "word") == "word":
            heard.append({"word": text, "start": float(w["start"]), "end": float(w["end"])})
    return heard or None, path


def align(script: list[str], heard: list[dict]):
    """Keep the script's spelling, take times from what Whisper heard."""
    norm = lambda w: re.sub(r"[^a-z0-9']", "", w.lower())
    sm = difflib.SequenceMatcher(a=[norm(w) for w in script], b=[norm(h["word"]) for h in heard], autojunk=False)
    times = [None] * len(script)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            times[a + k] = (heard[b + k]["start"], heard[b + k]["end"])
    out = []
    for i, w in enumerate(script):
        if times[i] is None:
            prev = next((times[j] for j in range(i - 1, -1, -1) if times[j]), (0.0, 0.0))
            nxt = next((times[j] for j in range(i + 1, len(script)) if times[j]), (prev[1] + 0.4, prev[1] + 0.8))
            times[i] = (prev[1], max(prev[1] + 0.05, nxt[0]))
        out.append({"word": w, "start": round(times[i][0], 3), "end": round(times[i][1], 3)})
    return out


def no_voice(script: str, per_chunk: float = 1.1):
    """Captions only: each chunk gets `per_chunk` seconds, words spread inside it."""
    from .captions import chunk_words
    words = [{"word": w, "start": 0.0, "end": 0.0} for w in script_words(script)]
    t = 0.0
    for c in chunk_words(words):
        n = len(c["words"])
        for k, i in enumerate(c["words"]):
            words[i]["start"] = round(t + per_chunk * k / n, 3)
            words[i]["end"] = round(t + per_chunk * (k + 1) / n, 3)
        t += per_chunk
    return words


def time_words(script: str, voice: str | None = None, method: str = "auto"):
    """Returns (words, how): words = [{word, start, end}]."""
    if not voice:
        return no_voice(script), "no voice: 1.1 s per caption chunk"
    words = script_words(script)
    heard, src = sidecar_words(voice)
    if heard:
        return align(words, heard), f"word times from {os.path.basename(src)}"
    if method in ("auto", "whisper"):
        heard = whisper_words(voice)
        if heard:
            return align(words, heard), "whisper word timestamps"
        if method == "whisper":
            raise RuntimeError("Whisper is not installed: pip install faster-whisper")
    return by_length(words, speech_segments(voice)), "script spread across the speech by word length"
