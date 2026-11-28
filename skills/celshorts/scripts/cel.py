#!/usr/bin/env python3
"""celshorts command line.

  python cel.py doctor                        check Python, ffmpeg, rasterisers, Whisper, the caption font
  python cel.py new <folder>                  scaffold a project: world, cast, sets, story, sheets
  python cel.py timing <story.py>             word times, caption chunks, shot lengths, pace numbers
  python cel.py design <story.py>             stage 2: design sheet of cast, poses, sets and locked palette
  python cel.py stills <story.py>             stage 3: one finished still per shot and a contact sheet
  python cel.py render <story.py> [--jobs N] [--shots 2,5]
                                              stage 5 and 6: every shot, concat, sound, final.mp4
  python cel.py audit <story.py>              stage 7: the measurable rules, then the checklist
  python cel.py finish <frames dir> <out dir> [--script script.txt] [--voice voice.wav]
                                              the old-cartoon pass on frames from any other renderer,
                                              then the captions on top
  python cel.py compare <still.png> <ref.png> side by side at full size and pixel level, with metrics
  python cel.py sheet <stills dir> <out.png>   a contact sheet from any folder of stills
  python cel.py export <story.py> <out dir> [--zooms 1,1.6,3.6]
                                              every part, prop and set layer as PNG plus rig.json, for
                                              Remotion, HyperFrames or Blender (the hybrid pipelines)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def cmd_doctor(a):
    ok = True
    print(f"python      {sys.version.split()[0]}")
    for mod in ("PIL", "numpy", "scipy"):
        try:
            m = __import__(mod)
            print(f"{mod:11} {getattr(m, '__version__', 'ok')}")
        except ImportError:
            ok = False
            print(f"{mod:11} MISSING  (pip install {'pillow' if mod == 'PIL' else mod})")
    ff = shutil.which("ffmpeg")
    if ff:
        enc = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
        print(f"ffmpeg      {ff}  libx264: {'yes' if ' libx264 ' in enc else 'NO'}")
        ok &= " libx264 " in enc
    else:
        ok = False
        print("ffmpeg      MISSING  (needed to encode; install ffmpeg with libx264)")
    from celkit.raster import available_backends, backend
    print(f"raster      {backend()}  (available: {', '.join(available_backends())}; rsvg-convert is the source pipeline, builtin needs nothing)")
    from celkit.timing import whisper_words  # noqa: F401
    have_w = any(__import__("importlib").util.find_spec(m) for m in ("faster_whisper", "whisper"))
    print(f"whisper     {'yes' if have_w else 'no  (word times fall back to spreading the script across the audio; pip install faster-whisper for exact times)'}")
    from celkit.captions import FONT
    print(f"font        {'ok' if os.path.exists(FONT) else 'MISSING'}  {os.path.normpath(FONT)}")
    print("ready" if ok else "not ready: fix the MISSING lines (ask the user before installing anything)")
    return 0 if ok else 1


def cmd_new(a):
    dst = os.path.abspath(a.folder)
    os.makedirs(dst, exist_ok=True)
    tpl = os.path.join(HERE, "..", "assets", "templates")
    for name in ("world.py", "cast.py", "sets.py", "story.py", "design-sheet.md", "shot-list.md"):
        src = os.path.join(tpl, name)
        out = os.path.join(dst, name)
        if os.path.exists(out):
            print(f"kept     {out}")
            continue
        text = open(src, encoding="utf-8").read().replace("{{SCRIPTS}}", HERE.replace("\\", "/"))
        open(out, "w", encoding="utf-8").write(text)
        print(f"wrote    {out}")
    for sub in ("audio", "sfx", "refs"):
        os.makedirs(os.path.join(dst, sub), exist_ok=True)
    print("next: fill world.py, cast.py, sets.py and story.py stage by stage (see SKILL.md); run `cel.py design story.py` to see the placeholders")


def _load(path):
    from celkit.render import load_story, prune_cache
    story = load_story(path)
    prune_cache(story)
    return story


def _mod(path):
    from celkit.render import load_module, prune_cache
    mod = load_module(path)
    prune_cache(mod.STORY)
    return mod


def cmd_timing(a):
    from celkit.render import Plan
    story = _load(a.story)
    plan = Plan(story)
    s = plan.summary()
    print(f"{story.title}: {s['seconds']} s, {s['shots']} shots, {s['words']} words, {s['words_per_second']} words/s ({plan.timing})")
    for i, sp in enumerate(plan.shots):
        words = " ".join(w["word"] for w in plan.words[sp.shot.words[0]:sp.shot.words[1] + 1]) if sp.shot.words else ""
        whip = f"whip-{sp.whip_in[0]}" if sp.whip_in else "open"
        print(f"  {i + 1:2}. {sp.start:6.2f}-{sp.end:6.2f}s {sp.seconds:4.2f}s {sp.shot.framing:9} {whip:10} {words}")
    print("captions: " + " | ".join(c["text"] for c in plan.chunks))
    print(f"sound events: {len(plan.sfx)} ({s['sfx_per_10s']} per 10 s)")


def cmd_design(a):
    from celkit.sheets import design_sheet
    mod = _mod(a.story)
    story = mod.STORY
    os.makedirs(story.out, exist_ok=True)
    cast = getattr(mod, "CAST", [])
    sets = getattr(mod, "SET_VIEWS", [])
    out = design_sheet(story, cast, sets, os.path.join(story.out, "design-sheet.png"))
    print(f"wrote {out}")
    if story.palette.warnings:
        print("palette warnings:\n  " + "\n  ".join(story.palette.warnings))


def cmd_stills(a):
    from celkit.render import Compositor, Plan, contact_sheet, still
    from celkit.finish import Finisher
    from celkit.captions import Captioner
    story = _load(a.story)
    plan = Plan(story)
    out = os.path.join(story.out, "stills")
    os.makedirs(out, exist_ok=True)
    comp, fin, cap = Compositor(story, plan), Finisher(story.size, story.fps, **story.finish), Captioner(story.size, story.fps, upper=story.upper_captions)
    imgs = []
    for i, sp in enumerate(plan.shots):
        img, info = still(story, plan, i, a.at, comp, fin, cap)
        p = os.path.join(out, f"{i + 1:02d}-{sp.shot.name}.png")
        img.save(p)
        imgs.append(img)
        print(f"  {p}  faces {info['faces']}")
    print(f"contact sheet: {contact_sheet(story, plan, imgs, os.path.join(story.out, 'contact-sheet.png'))}")


def cmd_render(a):
    from celkit.render import render
    story = _load(a.story)
    only = a.shots.split(",") if a.shots else None
    rep = render(story, jobs=a.jobs, story_path=os.path.abspath(a.story), only=only)
    for st in rep["shots"]:
        print(f"  {st['shot']:14} {st['frames']:4} frames  {st['seconds_to_render']:6.1f} s")
    if rep.get("final"):
        print(f"final: {rep['final']}")


def cmd_audit(a):
    from celkit.audit import check, print_rows, registry
    from celkit.render import Plan
    mod = _mod(a.story)
    story = mod.STORY
    plan = Plan(story)
    rp = os.path.join(story.out, "report.json")
    report = json.load(open(rp)) if os.path.exists(rp) else None
    cast = getattr(mod, "CAST", [])
    rows = check(story, plan, report, cast)
    fails = print_rows(rows)
    clashes = registry(story, os.path.dirname(os.path.abspath(a.story)), cast, [v[0] for v in getattr(mod, "SET_VIEWS", [])])
    if clashes:
        print("\n  REUSE from earlier stories (the videos will look mass produced):\n    " + "\n    ".join(clashes))
    if not report:
        print("\n  (no report.json yet: render first for the motion, caption and face checks)")
    print("\n  Now run the gotchas checklist in references/quality-gates.md against the stills, by eye.")
    return 1 if fails else 0


def cmd_finish(a):
    """The old-cartoon pass on frames from any renderer; with --script, captions are burned on after it."""
    import numpy as np
    from PIL import Image
    from celkit.finish import Finisher
    files = sorted(f for f in os.listdir(a.frames) if f.lower().endswith((".png", ".jpg")))
    os.makedirs(a.out, exist_ok=True)
    chunks, cap, fin = None, None, None
    if a.script:
        from celkit.captions import Captioner, chunk_words
        from celkit.timing import time_words
        with open(a.script, encoding="utf-8") as fh:
            words, how = time_words(fh.read(), a.voice)
        chunks = chunk_words(words)
        print(f"captions: {len(chunks)} chunks, word times from {how}")
    for i, f in enumerate(files):
        m = re.search(r"(\d+)\D*$", os.path.splitext(f)[0])
        n = int(m.group(1)) if m else i   # frame number from the file name, so stills and ranges time right
        img = Image.open(os.path.join(a.frames, f)).convert("RGB")
        fin = fin or Finisher(img.size, a.fps)
        rgb = fin(np.asarray(img), n)
        if chunks:
            cap = cap or Captioner(img.size, a.fps, upper=a.upper)
            rgb = cap.burn(rgb, chunks, n / a.fps, n)[0]
        Image.fromarray(rgb).save(os.path.join(a.out, f))
    print(f"finished {len(files)} frames into {a.out}")


def cmd_sheet(a):
    """A contact sheet from any folder of stills (for pipelines other than the kit)."""
    from PIL import Image, ImageDraw
    files = sorted(f for f in os.listdir(a.stills) if f.lower().endswith((".png", ".jpg")))
    if not files:
        print("no stills found")
        return 1
    imgs = [Image.open(os.path.join(a.stills, f)).convert("RGB") for f in files]
    tw = 300
    th = int(tw * imgs[0].height / imgs[0].width)
    pad, cols = 16, max(1, a.cols)
    rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (pad + cols * (tw + pad), pad + rows * (th + 30 + pad)), (23, 11, 8))
    dr = ImageDraw.Draw(sheet)
    for k, (f, im) in enumerate(zip(files, imgs)):
        x, y = pad + (k % cols) * (tw + pad), pad + (k // cols) * (th + 30 + pad)
        sheet.paste(im.resize((tw, th), Image.LANCZOS), (x, y))
        dr.text((x, y + th + 6), f"{k + 1}. {os.path.splitext(f)[0]}", fill=(243, 226, 192))
    sheet.save(a.out)
    print(f"contact sheet: {a.out}")


def cmd_compare(a):
    from PIL import Image
    from celkit.compare import metrics, side_by_side
    mine, ref = Image.open(a.still), Image.open(a.ref)
    out = a.out or os.path.splitext(a.still)[0] + "-vs-ref.png"
    side_by_side(mine, ref, out)
    m1, m2 = metrics(mine), metrics(ref)
    w = max(len(k) for k in m1) + 2
    print(f"  {'metric':<{w}} {'yours':>18} {'reference':>18}")
    for k in m1:
        print(f"  {k:<{w}} {m1[k]:>18} {m2.get(k, '-'):>18}")
    print(f"\n  side by side: {out}\n  Look at both at pixel level, then give an honest closeness percentage and list what still gives it away. Do not round up.")


def cmd_export(a):
    """Draw every part variant, prop and set layer with the kit and save them for another tool to move."""
    from celkit.cache import Cache
    from celkit.core import set_seed
    from celkit.render import _cornered
    mod = _mod(a.story)
    story = mod.STORY
    set_seed(story.seed)
    pal = story.palette
    zooms = [float(z) for z in a.zooms.split(",")]
    out = os.path.abspath(a.out)
    cache = Cache(None)

    def slug(text):
        return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-") or "x"

    def save(rel, r):
        path = os.path.join(out, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        r.img.convert("RGBA").save(path)
        return {"file": rel, "x0": r.x0, "y0": r.y0, "scale": r.scale, "anchors": {k: list(v) for k, v in r.anchors.items()}}

    rig = {"notes": ["file pixel (0, 0) is design unit (x0, y0); scale is pixels per design unit",
                     "matrix [a, b, c, d, e, f] maps x' = a*x + b*y + c, y' = d*x + e*y + f",
                     "camera and parallax: references/animation-principles.md section 3",
                     "pick the zoom closest to the shot's zoom so lines stay 3 to 5 px"],
           "size": list(story.size), "fps": story.fps, "seed": story.seed, "palette": pal.base, "zooms": zooms,
           "characters": {}, "props": {}, "sets": {}}
    for ch in getattr(mod, "CAST", []):
        parts = {}
        for name, part in ch.parts.items():
            vs = {}
            for v in part.variants:
                vs[v] = [save(f"cast/{slug(ch.name)}/{slug(name)}/{slug(v)}@{z:g}.png",
                              cache.get((ch.name, name, v), lambda d, part=part, v=v: part.fn(d, v), pal, z)) for z in zooms]
            parts[name] = {"parent": part.parent, "at": list(part.at), "z": part.z, "side": part.side, "tags": sorted(part.tags), "variants": vs}
        rig["characters"][ch.name] = {"height": ch.height, "face": list(ch.face), "lead": ch.lead, "parts": parts, "acts": ch.acts}
        print(f"  cast   {ch.name}: {sum(len(p.variants) for p in ch.parts.values())} drawings x {len(zooms)} zooms")
    props = {}
    for shot in story.shots:
        for pr in shot.props:
            props.setdefault(pr.name, pr)
    for name, pr in props.items():
        rig["props"][name] = [save(f"props/{slug(name)}@{z:g}.png", cache.get(("prop", name), pr.fn, pal, z)) for z in zooms]
    for st, _cam in getattr(mod, "SET_VIEWS", []):
        corner = getattr(st, "corner", None)
        sz = max(1.0, (st.home or (0, 0, 1.0))[2])
        layers = []
        for L in st.layers:
            info = save(f"sets/{slug(st.name)}/{slug(L.name)}.png", cache.get((st.name, "layer", L.name), _cornered(L.fn, corner), pal, sz))
            info.update({"name": L.name, "depth": L.depth, "z": L.z, "solid": L.solid, "focus": L.focus, "matrix": list(st.matrix(L.depth))})
            layers.append(info)
        life = []
        for item in st.life:
            desc = {"kind": type(item).__name__}
            desc.update({k: v for k, v in vars(item).items() if isinstance(v, (int, float, str, bool, tuple, list, type(None)))})
            if callable(getattr(item, "fn", None)):
                desc["drawing"] = save(f"sets/{slug(st.name)}/life-{slug(item.name)}.png", cache.get((st.name, "life", item.name), _cornered(item.fn, corner), pal, sz))
            life.append(desc)
        rig["sets"][st.name] = {"light": st.light, "sun": st.sun, "bounds": st.bounds, "home": st.home, "layers": layers, "life": life}
        print(f"  set    {st.name}: {len(layers)} layers, {len(life)} life")
    with open(os.path.join(out, "rig.json"), "w", encoding="utf-8") as fh:
        json.dump(rig, fh, indent=1, default=list)
    print(f"wrote {os.path.join(out, 'rig.json')}")


def main():
    p = argparse.ArgumentParser(prog="cel.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor").set_defaults(fn=cmd_doctor)
    s = sub.add_parser("new"); s.add_argument("folder"); s.set_defaults(fn=cmd_new)
    for name, fn in (("timing", cmd_timing), ("design", cmd_design), ("audit", cmd_audit)):
        s = sub.add_parser(name); s.add_argument("story"); s.set_defaults(fn=fn)
    s = sub.add_parser("stills"); s.add_argument("story"); s.add_argument("--at", type=float, default=0.55); s.set_defaults(fn=cmd_stills)
    s = sub.add_parser("render"); s.add_argument("story"); s.add_argument("--jobs", type=int, default=1); s.add_argument("--shots"); s.set_defaults(fn=cmd_render)
    s = sub.add_parser("finish"); s.add_argument("frames"); s.add_argument("out"); s.add_argument("--fps", type=int, default=30)
    s.add_argument("--script", help="text file of the script: burn timed captions after the finish")
    s.add_argument("--voice", help="voiceover to time the words from (else 1.1 s per caption chunk)")
    s.add_argument("--upper", action="store_true", help="captions in capitals"); s.set_defaults(fn=cmd_finish)
    s = sub.add_parser("compare"); s.add_argument("still"); s.add_argument("ref"); s.add_argument("--out"); s.set_defaults(fn=cmd_compare)
    s = sub.add_parser("sheet"); s.add_argument("stills"); s.add_argument("out"); s.add_argument("--cols", type=int, default=4); s.set_defaults(fn=cmd_sheet)
    s = sub.add_parser("export"); s.add_argument("story"); s.add_argument("out"); s.add_argument("--zooms", default="1,1.6,3.6"); s.set_defaults(fn=cmd_export)
    a = p.parse_args()
    sys.exit(a.fn(a) or 0)


if __name__ == "__main__":
    main()
