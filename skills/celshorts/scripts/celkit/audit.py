"""celkit audit: the measurable rules, checked against the plan and the render report.
Everything a number can catch is here; the rest is the gotchas checklist in quality-gates.md."""
from __future__ import annotations

import json
import os
import re

from .anatomy import parse_variant

REQUIRED_HEADS = ("neutral", "blink", "anger", "shock")


def _row(rows, ok, rule, detail):
    rows.append(("PASS" if ok is True else "WARN" if ok is None else "FAIL", rule, detail))


def check(story, plan, report=None, cast=()):
    rows = []
    s = plan.summary()
    fps = story.fps
    wps = s["words_per_second"]
    if story.voice:
        _row(rows, 3.1 <= wps <= 3.9 or None, "Script density about 3.5 words per second", f"{wps} words/s")
    else:
        per = [c["end"] - c["start"] for c in plan.chunks]
        avg = sum(per) / max(1, len(per))
        _row(rows, 0.95 <= avg <= 1.25, "Captions only: about 1.1 s per chunk", f"{avg:.2f} s per chunk")
    sizes = [len(c["text"].split()) for c in plan.chunks]
    _row(rows, all(1 <= n <= 3 for n in sizes), "Caption chunks are 1 to 3 words", f"sizes {sorted(set(sizes))}")
    lens = [sp.seconds for sp in plan.shots]
    avg = sum(lens) / len(lens)
    _row(rows, (1.8 <= avg <= 2.8) or None, "Picture changes about every 2.3 s", f"average shot {avg:.2f} s, longest {max(lens):.2f} s")
    _row(rows, max(lens) <= 4.0 or None, "No shot holds longer than 4 s", f"longest {max(lens):.2f} s")
    fr = s["framings"]
    rep = [i + 1 for i in range(1, len(fr)) if fr[i] == fr[i - 1]]
    _row(rows, not rep, "Never the same framing twice in a row", "ok" if not rep else f"repeats at shots {rep}")
    missing = [f for f in ("CU", "WIDE", "INSERT", "REACTION") if f not in fr]
    _row(rows, not missing or None, "Rhythm cycles close-up, wide, prop insert, reaction", "all four used" if not missing else f"missing {missing}")
    _row(rows, s["reaction_share"] >= 0.25, "A second character reacts in at least a quarter of shots", f"{s['reaction_share'] * 100:.0f} percent")
    whips = [sp for sp in plan.shots[1:] if not sp.whip_in]
    _row(rows, not whips, "No hard cuts: every change is a 4 to 6 frame whip", "all shots whip in" if not whips else f"{len(whips)} hard cuts")
    if story.voice or story.sfx_pack or story.synth_sfx:
        dens = s["sfx_per_10s"]
        _row(rows, (6 <= dens <= 10) or None, "About 8 sound effects per 10 s", f"{dens} per 10 s")
    warn = story.palette.warnings
    _row(rows, (not warn) or None, "Palette: one blue, one warm skin, one pale, 1 or 2 accents", "; ".join(warn) or f"{len(story.palette.base)} colours locked")
    for ch in cast:
        if not ch.lead or "head" not in ch.parts:
            continue
        heads = {parse_variant(v)[0] for v in ch.heads()}
        need = [h for h in REQUIRED_HEADS if h not in heads] + ([] if heads & {"smug", "joy"} else ["smug or joy"])
        _row(rows, not need, f"{ch.name}: at least five heads", f"has {sorted(heads)}" if not need else f"missing {need}")
        for hand in ("hand_l", "hand_r"):
            if hand not in ch.parts:
                _row(rows, None, f"{ch.name}: two separate hands", f"no part named {hand}")
    if report:
        motion = [m for st in report["shots"] for m in st["motion"][1:]]
        moving = sum(1 for m in motion if m > 0.03) / max(1, len(motion))
        _row(rows, moving >= 0.95, "Something moves in at least 95 percent of frames", f"{moving * 100:.1f} percent of frames")
        blocked = sum(st["caption_blocked"] for st in report["shots"])
        _row(rows, blocked == 0 or None, "Captions clear of faces and hands", f"{blocked} frames where no clear spot existed")
        clamped = sum(st["clamped"] for st in report["shots"])
        _row(rows, True if clamped == 0 else None, "Camera never shows past the set edge", "never needed" if not clamped else f"clamped on {clamped} frames (check those framings)")
        holds = []
        for st in report["shots"]:
            runs = {}   # who -> [current drawing, run length]
            for faces in st["faces"] + [{}]:
                for who in set(runs) | set(faces):
                    v = faces.get(who)
                    cur = runs.setdefault(who, [None, 0])
                    if v == cur[0]:
                        cur[1] += 1
                        continue
                    if cur[0] is not None:
                        holds.append((cur[1] / fps, st["shot"], who, cur[0]))
                    runs[who] = [v, 1]
        if holds:
            sec, shot, who, v = max(holds)
            expr = v.split("+")[0]
            hint = "" if sec <= 0.9 else f"; draw {expr}+look_l, {expr}+look_r or {expr}+talk so the face can change"
            _row(rows, sec <= 0.9 or None, "Faces change every 0.3 to 0.8 s while on screen",
                 f"longest hold {sec:.2f} s: {who} '{v}' in {shot}{hint}")
    return rows


def registry(story, project_dir, cast, sets):
    """Record this story's cast, sets and palette next to the project and flag reuse from earlier stories."""
    root = os.path.dirname(os.path.abspath(project_dir))
    path = os.path.join(root, ".celshorts-registry.json")
    data = json.load(open(path)) if os.path.exists(path) else {}
    me = os.path.basename(os.path.abspath(project_dir))
    sig = {"cast": sorted(c.name for c in cast), "sets": sorted(s.name for s in sets), "palette": sorted(story.palette.base.values())}
    clashes = []
    for other, o in data.items():
        if other == me:
            continue
        same = set(sig["cast"]) & set(o["cast"]) | set(sig["sets"]) & set(o["sets"])
        if same:
            clashes.append(f"{other}: reuses {sorted(same)}")
        if sig["palette"] == o["palette"]:
            clashes.append(f"{other}: identical palette")
    data[me] = sig
    json.dump(data, open(path, "w"), indent=1)
    return clashes


def print_rows(rows):
    w = max(len(r[1]) for r in rows) + 2
    for status, rule, detail in rows:
        print(f"  {status:5} {rule:<{w}} {detail}")
    fails = sum(1 for r in rows if r[0] == "FAIL")
    warns = sum(1 for r in rows if r[0] == "WARN")
    print(f"\n  {len(rows) - fails - warns} pass, {warns} warn, {fails} fail")
    return fails
