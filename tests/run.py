"""Lean checks for celshorts. Run from anywhere: python tests/run.py   (about 15 s)

1 the SVG writer emits filled paths only, never a stroke
2 a part redraws identically (fixed seed per part)
3 the palette refuses tone names outside the lock
4 caption chunks are 1 to 3 words
5 the example plans and passes the plan rows of the audit
6 a small finished still of the example renders
7 a project scaffolded from the templates passes timing, design and audit
8 word times load from a voice.words.json next to the voiceover
9 the mix takes an event's own sound file and a music bed
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "celshorts")
SCRIPTS = os.path.join(SKILL, "scripts")
EXAMPLE = os.path.join(SKILL, "assets", "example", "story.py")
sys.path.insert(0, SCRIPTS)

import numpy as np  # noqa: E402

from celkit.audit import check  # noqa: E402
from celkit.captions import chunk_words  # noqa: E402
from celkit.ink import Drawing  # noqa: E402
from celkit.raster import to_svg  # noqa: E402
from celkit.render import Plan, load_module, still  # noqa: E402

MOD = load_module(EXAMPLE)
STORY = MOD.STORY


def draw(char, part, variant):
    d = Drawing(STORY.palette, ppu=1.0, name=f"{char.name}/{part}/{variant}")
    char.parts[part].fn(d, variant)
    return d


def no_stroke():
    for char in MOD.CAST:
        for v in char.parts["head"].variants:
            svg = to_svg(draw(char, "head", v))
            assert "stroke" not in svg, f"{char.name} head {v} has a stroke"
            assert "<path" in svg


def deterministic():
    lead = MOD.CAST[0]
    a, b = draw(lead, "head", "smug"), draw(lead, "head", "smug")
    assert len(a.shapes) == len(b.shapes) > 50
    for s, t in zip(a.shapes, b.shapes):
        assert s.color == t.color and all(np.array_equal(p, q) for p, q in zip(s.polys, t.polys)), "a shape changed between draws"


def palette_lock():
    pal = STORY.palette
    assert pal["skin.shade"].startswith("#")
    try:
        pal["brown"]
    except KeyError:
        return
    raise AssertionError("an unknown tone name was accepted")


def chunks():
    plan = Plan(STORY)
    sizes = [len(c["text"].split()) for c in chunk_words(plan.words)]
    assert sizes and all(1 <= n <= 3 for n in sizes), sizes


def plan_audit():
    plan = Plan(STORY)
    fails = [r for r in check(STORY, plan, None, MOD.CAST) if r[0] == "FAIL"]
    assert not fails, fails


def small_still():
    tmp = tempfile.mkdtemp(prefix="cel-still-")
    STORY.size, STORY.out = (270, 480), tmp
    try:
        img, info = still(STORY, Plan(STORY), 0, 0.55)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    a = np.asarray(img)
    assert img.size == (270, 480) and a.std() > 20, "blank or wrong-sized still"
    assert info["faces"], "no faces reported"


def template_project():
    tmp = tempfile.mkdtemp(prefix="cel-tpl-")
    proj = os.path.join(tmp, "project")   # the reuse registry lands in tmp, not next to real projects
    cel = [sys.executable, os.path.join(SCRIPTS, "cel.py")]
    try:
        for args in (["new", proj], ["timing", os.path.join(proj, "story.py")], ["design", os.path.join(proj, "story.py")],
                     ["audit", os.path.join(proj, "story.py")]):
            r = subprocess.run(cel + args, capture_output=True, text=True)
            assert r.returncode == 0, f"cel.py {args[0]} failed:\n{r.stdout[-800:]}{r.stderr[-1500:]}"
        assert os.path.exists(os.path.join(proj, "build", "design-sheet.png"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def word_times_file():
    from celkit.timing import time_words
    tmp = tempfile.mkdtemp(prefix="cel-words-")
    try:
        with open(os.path.join(tmp, "voice.words.json"), "w", encoding="utf-8") as fh:
            json.dump({"words": [{"text": "One", "start": 0.1, "end": 0.4, "type": "word"}, {"text": " ", "start": 0.4, "end": 0.5, "type": "spacing"},
                                 {"text": "two", "start": 0.5, "end": 0.8, "type": "word"}, {"text": "three.", "start": 0.9, "end": 1.3, "type": "word"}]}, fh)
        words, how = time_words("One two three.", os.path.join(tmp, "voice.mp3"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    assert how == "word times from voice.words.json", how
    assert [w["word"] for w in words] == ["One", "two", "three."] and words[2]["start"] == 0.9, words


def tone(path, hz, seconds, sr=48000):
    t = np.arange(int(seconds * sr)) / sr
    pcm = (np.sin(2 * np.pi * hz * t) * np.exp(-t * 3) * 20000).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def music_and_event_file():
    from celkit import sound
    tmp = tempfile.mkdtemp(prefix="cel-mix-")
    try:
        clink, music, out = (os.path.join(tmp, n) for n in ("coin-clink.wav", "music.wav", "mix.wav"))
        tone(clink, 1800, 0.3)
        tone(music, 220, 1.0)
        placed = sound.place([(0.5, clink), (1.2, "whoosh")], None, synthesize=True)
        assert [p[2] for p in placed] == ["coin-clink", "whoosh"], [p[2] for p in placed]
        sound.mix(2.0, placed, None, out, music=music)
        with wave.open(out) as w:
            a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
            assert abs(w.getnframes() / w.getframerate() - 2.0) < 0.01
        assert np.abs(a[: 48000 // 4]).max() > 50, "no music under the first quarter second"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    tests = [("SVG has filled paths only", no_stroke), ("parts redraw identically", deterministic),
             ("palette refuses unknown tones", palette_lock), ("caption chunks are 1 to 3 words", chunks),
             ("example passes the plan audit", plan_audit), ("a small finished still renders", small_still),
             ("template project runs timing, design and audit", template_project),
             ("word times load from voice.words.json", word_times_file), ("mix takes an event file and a music bed", music_and_event_file)]
    t0, failed = time.time(), 0
    for name, fn in tests:
        t = time.time()
        try:
            fn()
            print(f"  ok    {name}  ({time.time() - t:.1f} s)")
        except Exception as e:  # report every failure, then exit non-zero
            failed += 1
            print(f"  FAIL  {name}: {e}")
    print(f"\n  {len(tests) - failed} passed, {failed} failed in {time.time() - t0:.0f} s")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
