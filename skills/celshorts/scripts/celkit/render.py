"""celkit render: plan the timings, compose every frame, finish it, burn captions, encode.

Per frame: pose the joints, multiply by the camera matrix, and draw each cached layer straight to
the output size with one affine transform. The finish runs on the whole composed frame, captions
go on after it. One mp4 per shot (libx264, CRF 17) with the whips inside the shot files, joined
with the concat demuxer and stream copy. Sound is added last with the video stream copied.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import sound
from .cache import Cache, bucket
from .camera import clamp, view
from .captions import Captioner, chunk_words
from .core import IDENTITY, apply, chain, invert, mscale, rotate, scale, set_seed, translate
from .finish import Finisher
from .ink import LINE_SCALE, Drawing
from .rig import Performance, snap, world_transforms
from .story import DEFOCUS
from .timing import time_words

LEAD = 0.12      # the picture changes just before the word it illustrates
TAIL = 0.6       # the last shot holds this long after the last word
WHIP = (2, 3)    # frames of whip at the end of a shot and the start of the next (4 to 6 in total)


def load_module(path: str):
    """Import a story file. Its folder goes on sys.path so it can import its own cast and set files."""
    path = os.path.abspath(path)
    spec = importlib.util.spec_from_file_location("story_" + re.sub(r"\W", "_", path), path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(path))
    spec.loader.exec_module(mod)
    story = getattr(mod, "STORY")
    story.src_dir = os.path.dirname(path)
    if not os.path.isabs(story.out):
        story.out = os.path.join(story.src_dir, story.out)
    for attr in ("voice", "sfx_pack", "music"):   # audio paths are relative to the story folder
        val = getattr(story, attr, None)
        if val and not os.path.isabs(val):
            setattr(story, attr, os.path.join(story.src_dir, val))
    return mod


def load_story(path: str):
    return load_module(path).STORY


def code_stamp(story) -> str:
    """Hash of the kit and the story folder's .py files: any edit gives the drawing cache a fresh folder."""
    h = hashlib.blake2b(digest_size=6)
    for folder in (os.path.dirname(os.path.abspath(__file__)), getattr(story, "src_dir", None) or os.path.dirname(story.out)):
        for f in sorted(os.listdir(folder)):
            if f.endswith(".py"):
                with open(os.path.join(folder, f), "rb") as fh:
                    h.update(fh.read())
    return h.hexdigest()


def prune_cache(story):
    """Delete drawing caches made by older versions of the code (run in the main process only)."""
    root = os.path.join(story.out, "cache")
    keep = code_stamp(story)
    if os.path.isdir(root):
        for name in os.listdir(root):
            p = os.path.join(root, name)
            if name != keep and os.path.isdir(p):
                shutil.rmtree(p, ignore_errors=True)


# ---------------------------------------------------------------- planning
class ShotPlan:
    def __init__(self, shot, index):
        self.shot, self.index = shot, index
        self.start = self.end = 0.0
        self.f0 = self.f1 = 0
        self.perfs = []
        self.whip_in = None   # (kind, frames, dir)
        self.whip_out = None
        self.props = []
        self.punch = None     # (u, zoom multiplier) with word times resolved

    @property
    def frames(self):
        return self.f1 - self.f0

    @property
    def seconds(self):
        return self.end - self.start


def _norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def resolve(spec, sp, words):
    """A cue time: seconds from shot start, 'w:word' inside the shot, or 'w12' (a script word index)."""
    if spec is None:
        return None
    if isinstance(spec, (int, float)):
        return float(spec)
    s = str(spec)
    if s.startswith("w:"):
        target = _norm(s[2:])
        rng_ = range(sp.shot.words[0], sp.shot.words[1] + 1) if sp.shot.words else range(len(words))
        for i in rng_:
            if _norm(words[i]["word"]) == target:
                return max(0.0, words[i]["start"] - sp.start)
        raise ValueError(f"shot {sp.shot.name}: no word '{s[2:]}' in this shot")
    m = re.fullmatch(r"w(\d+)", s)
    if m:
        return max(0.0, words[int(m.group(1))]["start"] - sp.start)
    raise ValueError(f"bad time {spec!r}")


def resolve_story_time(spec, words):
    """A story-wide time for set life (Fog(start="w:fog")): seconds, 'w:word' (first time it is said) or 'w12'."""
    if spec is None or isinstance(spec, (int, float)):
        return spec
    s = str(spec)
    if s.startswith("w:"):
        target = _norm(s[2:])
        for w in words:
            if _norm(w["word"]) == target:
                return w["start"]
        raise ValueError(f"no word '{s[2:]}' in the script")
    m = re.fullmatch(r"w(\d+)", s)
    if m:
        return words[int(m.group(1))]["start"]
    raise ValueError(f"bad time {spec!r}")


class Plan:
    def __init__(self, story):
        self.story = story
        set_seed(story.seed)
        LINE_SCALE[0] = min(story.size) / 1080.0
        self.words, self.timing = time_words(story.script, story.voice)
        self.chunks = chunk_words(self.words) if story.captions else []
        shots = story.shots
        fps = story.fps
        if all(s.words is not None for s in shots):
            starts = [0.0] + [max(0.0, self.words[s.words[0]]["start"] - LEAD) for s in shots[1:]]
            last = self.words[shots[-1].words[1]]
            ends = starts[1:] + [last["end"] + TAIL]
        elif all(s.seconds for s in shots):
            starts, t = [], 0.0
            for s in shots:
                starts.append(t)
                t += s.seconds
            ends = starts[1:] + [t]
        else:
            raise ValueError("Give every shot words=(first, last), or give every shot seconds=...")
        self.shots = []
        for i, (s, a, b) in enumerate(zip(shots, starts, ends)):
            sp = ShotPlan(s, i)
            sp.start, sp.end = a, b
            sp.f0, sp.f1 = int(round(a * fps)), int(round(b * fps))
            if sp.frames < 6:
                raise ValueError(f"shot {s.name} is {sp.frames} frames; merge it or give it more words")
            self.shots.append(sp)
        self.total = self.shots[-1].end
        for sp in self.shots:
            sp.perfs = [Performance(a.char, [(resolve(t, sp, self.words), act) for t, act in a.cues], seed_key=sp.shot.name,
                                    cadence=a.cadence, start_act=a.start) for a in sp.shot.actors]
            sp.props = [(p, resolve(p.appear, sp, self.words)) for p in sp.shot.props]
            cp = sp.shot.cam.punch
            if cp:
                u = resolve(cp[0], sp, self.words) / max(sp.seconds, 1e-6) if isinstance(cp[0], str) else cp[0]
                sp.punch = (min(max(u, 0.0), 1.0), cp[1])
        for st in {id(sp.shot.set): sp.shot.set for sp in self.shots}.values():
            for life in st.life:
                if isinstance(getattr(life, "start", None), str):
                    life.start = resolve_story_time(life.start, self.words)
        for i in range(1, len(self.shots)):
            a, b = self.shots[i - 1], self.shots[i]
            kind = b.shot.whip or ("blur" if a.shot.set is b.shot.set else "zoom")
            dx = b.shot.cam.at(0, 1)["x"] - a.shot.cam.at(1, 1)["x"]
            d = 1 if (dx > 0 or (abs(dx) < 1 and i % 2)) else -1
            a.whip_out = (kind, WHIP[0], d)
            b.whip_in = (kind, WHIP[1], d)
        self.sfx = self._sfx()

    def _sfx(self):
        ev = []
        for i, sp in enumerate(self.shots):
            if sp.whip_in:
                ev.append((sp.start, "whoosh"))
            for perf in sp.perfs:
                for t, act in perf.cues:
                    if t is None or t <= 0.02:
                        continue
                    if act in ("shock", "fear"):
                        ev.append((sp.start + t, "sting"))
                    elif act == "anger":
                        ev.append((sp.start + t, "hit"))
            if sp.punch:
                ev.append((sp.start + sp.punch[0] * sp.seconds, "chime"))
            for p, at in sp.props:
                if at and at > 0.02:
                    ev.append((sp.start + at, "chime"))
            for t, kind in sp.shot.sfx:
                if sound.is_file_kind(kind):   # an event with its own sound file, relative to the story folder
                    kind = os.path.join(getattr(self.story, "src_dir", ""), kind)
                ev.append((sp.start + resolve(t, sp, self.words), kind))
        return sorted(ev)

    def summary(self):
        s = self.story
        n = len(self.shots)
        reacting = sum(1 for sp in self.shots if sp.shot.framing == "REACTION" or len(sp.shot.actors) >= 2)
        return {
            "title": s.title, "seconds": round(self.total, 2), "shots": n, "words": len(self.words),
            "words_per_second": round(len(self.words) / max(self.total, 1e-6), 2), "timing": self.timing,
            "avg_shot_seconds": round(self.total / n, 2), "framings": [sp.shot.framing for sp in self.shots],
            "reaction_share": round(reacting / n, 2), "sfx": len(self.sfx), "sfx_per_10s": round(sound.density(self.sfx, self.total), 1),
            "captions": [{"text": c["text"], "start": round(c["start"], 2), "end": round(c["end"], 2)} for c in self.chunks],
        }


# ---------------------------------------------------------------- composing
def _cornered(fn, corner):
    """Draw a set piece with sharp corners on (see Set(corner=...))."""
    if not corner:
        return fn

    def draw(d):
        d.corner = corner
        return fn(d)
    return draw


class Item:
    __slots__ = ("z", "depth", "key", "fn", "M", "op", "blur", "tags", "who", "cull")

    def __init__(self, z, depth, key, fn, M, op=1.0, blur=0.0, tags=(), who=None, cull=False):
        self.z, self.depth, self.key, self.fn, self.M, self.op, self.blur, self.tags, self.who = z, depth, key, fn, M, op, blur, tags, who
        self.cull = cull


class Compositor:
    def __init__(self, story, plan):
        self.story, self.plan = story, plan
        self.W, self.H = story.size
        self.pal = story.palette
        self.cache = Cache(os.path.join(story.out, "cache", code_stamp(story)), key=f"{story.seed}|{self.W}x{self.H}")
        self._bounds = {}
        self._peaks = {}
        self._views = {}

    def set_bounds(self, st):
        if st.name not in self._bounds:
            out = [(1.0,) + tuple(st.bounds)] if getattr(st, "bounds", None) else []
            for L in st.layers:
                if L.solid:
                    d = Drawing(self.pal, name=f"{st.name}/{L.name}")
                    d.anchors, d.glows = {}, []
                    L.fn(d)
                    x0, y0, x1, y1 = d.bounds()
                    (x0, y0), (x1, y1) = apply(st.matrix(L.depth), [(x0, y0), (x1, y1)])
                    out.append((L.depth, x0 + 2, y0 + 2, x1 - 2, y1 - 2))
            self._bounds[st.name] = out
        return self._bounds[st.name]

    def camera(self, sp, t, sub_extra=(0.0, 0.0, 1.0)):
        cam = sp.shot.cam.at(min(1.0, max(0.0, t / max(sp.seconds, 1e-6))), sp.seconds, sp.punch)
        cam, clamped = clamp(cam, self.set_bounds(sp.shot.set), (self.W, self.H))
        return cam, clamped

    def zoom_peak(self, sp):
        """The zoom a shot's drawings are made for: the middle (geometric mean) of the camera's zoom range
        over the shot, whips excluded. Lines stay within about 15 percent of their drawn width."""
        k = (id(sp), sp.seconds, self.W, self.H)
        if k not in self._peaks:
            n = max(2, int(sp.seconds * 30))
            zs = [self.camera(sp, sp.seconds * i / n)[0]["zoom"] for i in range(n + 1)]
            self._peaks[k] = math.sqrt(min(zs) * max(zs))
        return self._peaks[k]

    def layer_view(self, sp, it):
        """The part of a set layer (in its own du) that any frame of the shot can show, whips included."""
        k = (id(sp), it.key, self.W, self.H)
        if k in self._views:
            return self._views[k]
        n = max(1, sp.frames)
        times = [float(f) for f in range(0, n, 3)] + [n - 1.0]
        for w in (sp.whip_in, sp.whip_out):
            if w:
                times += [x * 0.5 - 0.5 for x in range(0, 2 * w[1] + 2)] if w is sp.whip_in else [n - 1 - x * 0.5 for x in range(0, 2 * w[1] + 2)]
        corners = [(0, 0), (self.W, 0), (self.W, self.H), (0, self.H)]
        xs, ys, zmin = [], [], 1e9
        for f in times:
            cam, _ = self.camera(sp, max(0.0, f) / self.story.fps)
            V = view(cam, it.depth, (self.W, self.H), (0.0, 0.0), self.whip_extra(sp, f))
            M = chain(V, it.M)
            zmin = min(zmin, mscale(M))
            for x, y in apply(invert(M), corners):
                xs.append(x)
                ys.append(y)
        pad = (40 + it.blur * 3) / max(zmin, 1e-6)
        v = (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)
        q = 64.0  # round outwards so nearby shots can share a drawing
        v = (math.floor(v[0] / q) * q, math.floor(v[1] / q) * q, math.ceil(v[2] / q) * q, math.ceil(v[3] / q) * q)
        self._views[k] = v
        return v

    def whip_extra(self, sp, f_local: float):
        """Screen offset and zoom multiplier for whip frames (f_local in frames from shot start)."""
        n = sp.frames
        if sp.whip_out and f_local > n - sp.whip_out[1] - 0.5:
            kind, k, d = sp.whip_out
            ph = (f_local - (n - k - 0.5)) / (k + 0.5)
            ph = min(1.0, max(0.0, ph))
            return (d * -self.W * 1.4 * ph * ph, 0.0, 1.0) if kind == "blur" else (0.0, 0.0, 1 + 1.7 * ph * ph)
        if sp.whip_in and f_local < sp.whip_in[1] - 0.5:
            kind, k, d = sp.whip_in
            ph = 1 - (f_local + 0.5) / (k + 0.0)
            ph = min(1.0, max(0.0, ph))
            return (d * self.W * 1.4 * ph * ph, 0.0, 1.0) if kind == "blur" else (0.0, 0.0, 1 + 1.4 * ph * ph)
        return (0.0, 0.0, 1.0)

    def items(self, sp, t, gt):
        shot = sp.shot
        st = shot.set
        blur = shot.defocus if shot.defocus is not None else DEFOCUS.get(shot.framing, 0.0)
        out = []
        corner = getattr(st, "corner", None)
        for L in st.layers:
            out.append(Item(L.z, L.depth, (st.name, "layer", L.name), _cornered(L.fn, corner), st.matrix(L.depth), 1.0, 0.0 if L.focus else blur,
                            cull=True))
        for life in st.life:
            Mp = st.matrix(life.depth)
            for key, fn, M, op in life.sprites(gt):
                out.append(Item(life.z, life.depth, (st.name, "life") + tuple(key), _cornered(fn, corner), chain(Mp, M), op,
                                blur * 0.8 if life.depth < 1.05 else 0.0))
        holders = {}
        for actor, perf in zip(shot.actors, sp.perfs):
            pose, extra = perf.state(t)
            root = chain(translate(actor.x, actor.y), scale(-actor.scale if actor.flip else actor.scale, actor.scale))
            tfs = world_transforms(actor.char, pose, root)
            for name, part in actor.char.parts.items():
                v = pose[name]["variant"] or part.variants[0]
                if v not in part.variants:
                    v = v.split("+")[0] if v.split("+")[0] in part.variants else part.variants[0]
                fn = (lambda d, part=part, v=v: part.fn(d, v))
                out.append(Item(actor.z + part.z * 0.001, actor.depth, (actor.char.name, name, v), fn, tfs[name], 1.0, 0.0,
                                tuple(part.tags), (actor.char.name, name, v)))
            holders[actor.char.name] = (actor, tfs, pose, extra)
        for prop, at in sp.props:
            M, z, op = self.prop_transform(prop, at, t, holders)
            if M is not None:
                out.append(Item(z, prop.depth, ("prop", prop.name), prop.fn, M, op, 0.0, ("prop",), ("prop", prop.name, "")))
        out.sort(key=lambda it: it.z)
        return out

    def prop_transform(self, prop, at, t, holders):
        k = 1.0
        if at is not None and at > 0:
            if t < at:
                return None, 0, 0
            k = snap(0.0, 1.0, t - at, overshoot=0.25, hz=2.6, decay=0.12)
        spin = rotate(prop.spin * t) if prop.spin else IDENTITY
        if prop.on:
            who, part, anchor = prop.on
            if who not in holders:
                return None, 0, 0
            actor, tfs, pose, extra = holders[who]
            v = pose[part]["variant"] or actor.char.parts[part].variants[0]
            r = self.cache.get((who, part, v), lambda d: actor.char.parts[part].fn(d, v), self.pal, 1.0)
            ax, ay = r.anchors.get(anchor, (0.0, 0.0))
            base = chain(tfs[part], translate(ax + prop.x, ay + prop.y))
            drop_at = extra.get("drop_at")
            if prop.drop and drop_at is not None and t >= drop_at:
                (hx, hy), = apply(base, [(0.0, 0.0)])
                dt = t - drop_at
                side = -1 if actor.flip else 1
                x = hx + side * 260 * dt
                y = hy - 620 * dt + 0.5 * 2400 * dt * dt
                return chain(translate(x, y), rotate(side * 600 * dt), scale(prop.scale * actor.scale)), actor.z + 0.05, 1.0
            return chain(base, scale(prop.scale * k), spin), actor.z + prop.z * 0.001, 1.0
        return chain(translate(prop.x, prop.y), scale(prop.scale * k), spin), prop.z, 1.0

    def compose(self, sp, f_local: float, out_scale: float = 1.0, image: bool = False):
        """The frame before the finish: (float32 RGB HxWx3 in 0..1, info), or a PIL image with image=True.
        out_scale < 1 draws a smaller frame from the same cached drawings (used for whip subframes)."""
        fps = self.story.fps
        t = f_local / fps
        gt = sp.start + t
        extra = self.whip_extra(sp, f_local)
        cam, clamped = self.camera(sp, t)
        zref = self.zoom_peak(sp)
        base = min(self.W, self.H) / 1080.0
        cw, ch = max(1, int(round(self.W * out_scale))), max(1, int(round(self.H * out_scale)))
        items = self.items(sp, t, gt)
        # The defocused set at the back is soft anyway: lay it down at half size, then scale up once.
        lead = 0
        while lead < len(items) and items[lead].blur >= 4:
            lead += 1
        low = lead >= 2 and out_scale >= 1.0
        canvas = Image.new("RGB", (cw // 2, ch // 2) if low else (cw, ch), (0, 0, 0))
        boxes, faces = [], {}
        keep = Image.new("L", (cw, ch), 0)  # face and hand pixels: captions stay off them
        for n, it in enumerate(items):
            if low and n == lead:
                canvas = canvas.resize((cw, ch), Image.BILINEAR)
            V = view(cam, it.depth, (self.W, self.H), (0.0, 0.0), extra)
            M = chain(V, it.M)
            s = mscale(M)
            if s < 1e-4:
                continue
            # One drawing per item per shot, sized for the shot's middle zoom: the camera moves over a
            # fixed drawing the way it moves over a painted background, and the next shot redraws it.
            s_ref = s / max(mscale(V), 1e-9) * (zref ** it.depth) * base
            b = bucket(s_ref * 0.5) if it.blur >= 4 else bucket(s_ref)  # a defocused set needs half the pixels
            r = self.cache.get(it.key, it.fn, self.pal, b, it.blur * b / s_ref if it.blur else 0.0, name="/".join(map(str, it.key)),
                               view=self.layer_view(sp, it) if it.cull else None)
            k = (0.5 if low and n < lead else 1.0) * out_scale
            guard = bool(it.tags) and bool({"face", "hand"} & set(it.tags))
            box = self._draw(canvas, r, chain(scale(k), M) if k != 1.0 else M, it.op, keep if guard else None)
            if box and guard:
                boxes.append(tuple(v / out_scale for v in box))
            if it.who and "face" in it.tags:
                faces[it.who[0]] = it.who[2]
        if low and lead == len(items):
            canvas = canvas.resize((cw, ch), Image.BILINEAR)
        info = {"boxes": boxes, "keep": keep, "faces": faces, "clamped": clamped, "cam": cam}
        if image:
            return canvas, info
        return np.asarray(canvas, dtype=np.float32) * (1.0 / 255.0), info

    def _draw(self, canvas, r, M, op, keep=None):
        """Resample one cached drawing into the frame with one affine and lay it over what is there."""
        w, h = r.img.size
        CW, CH = canvas.size
        Mf = chain(M, translate(r.x0, r.y0), scale(1.0 / r.scale))
        pts = apply(Mf, [(0, 0), (w, 0), (w, h), (0, h)])
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        bx0, by0 = max(0, int(math.floor(min(xs)))), max(0, int(math.floor(min(ys))))
        bx1, by1 = min(CW, int(math.ceil(max(xs)))), min(CH, int(math.ceil(max(ys))))
        if bx1 <= bx0 or by1 <= by0:
            return None
        inv = invert(chain(translate(-bx0, -by0), Mf))
        # premultiplied resampling (clean edges), then un-premultiply and paste with alpha: "over", in C
        region = r.img.transform((bx1 - bx0, by1 - by0), Image.AFFINE, inv, resample=Image.BILINEAR)
        region = region.convert("RGBA")
        mask = region.getchannel("A")
        if op < 0.999:
            mask = mask.point([int(v * op + 0.5) for v in range(256)])
        canvas.paste(region, (bx0, by0), mask)
        if keep is not None:
            keep.paste(255, (bx0, by0), mask)
        return (bx0, by0, bx1, by1)

    def caption_spots(self, sp, plan, cap):
        """Place every caption chunk that shows during this shot, looking at the face and hand pixels
        over the whole time it is up (sampled), so it never sits on a face or has to jump."""
        from PIL import ImageChops
        fps = self.story.fps
        for c in plan.chunks:
            a, b = max(c["start"], sp.start), min(c["end"], sp.end)
            if b <= a:
                continue
            union = None
            for u in (0.08, 0.35, 0.65, 0.92):
                f = min(sp.frames - 1.0, max(0.0, (a + (b - a) * u - sp.start) * fps))
                _, info = self.compose(sp, f, out_scale=0.25, image=True)
                union = info["keep"] if union is None else ImageChops.lighter(union, info["keep"])
            cap.spot(c, sp.index, union)

    def frame(self, sp, f_local: int):
        """Composed frame, uint8 RGB, and info. Whip frames average 12 half-size subframes across the
        frame's exposure and smear them along the move, so a whip reads as one streak, not copies."""
        whip = (sp.whip_out and f_local >= sp.frames - sp.whip_out[1]) or (sp.whip_in and f_local < sp.whip_in[1])
        if not whip:
            img, info = self.compose(sp, float(f_local), image=True)
            return np.asarray(img, dtype=np.uint8).copy(), info
        n = 12
        acc = None
        for i in range(n):
            img, info = self.compose(sp, f_local - 0.5 + (i + 0.5) / n, out_scale=0.5, image=True)
            a = np.asarray(img, dtype=np.float32)
            acc = a if acc is None else acc + a
        acc /= n
        kind = (sp.whip_in if f_local < (sp.whip_in or (0, 0))[1] else sp.whip_out)[0]
        if kind == "blur":  # finish the streak: a short box blur along the move
            e0 = self.whip_extra(sp, f_local - 0.5)[0]
            e1 = self.whip_extra(sp, f_local + 0.5)[0]
            span = int(min(120, abs(e1 - e0) * 0.5 / n * 1.5))
            if span >= 2:
                c = np.cumsum(np.pad(acc, ((0, 0), (span, span), (0, 0)), mode="edge"), axis=1)
                acc = (c[:, 2 * span:] - c[:, :-2 * span]) / (2 * span)
        else:
            acc = np.asarray(Image.fromarray(np.clip(acc + 0.5, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)), dtype=np.float32)
        out = Image.fromarray(np.clip(acc + 0.5, 0, 255).astype(np.uint8)).resize((self.W, self.H), Image.BILINEAR)
        return np.asarray(out, dtype=np.uint8).copy(), info


# ---------------------------------------------------------------- encoding
def _ffmpeg_writer(path, size, fps):
    W, H = size
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-profile:v", "high", "-g", str(fps * 2),
           "-bf", "2", "-movflags", "+faststart", path]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def render_shot(story, plan, index, comp=None, fin=None, cap=None, frames=None):
    """Render one shot to build/shots/NN-name.mp4. Returns its stats."""
    comp = comp or Compositor(story, plan)
    fin = fin or Finisher(story.size, story.fps, **story.finish)
    cap = cap or Captioner(story.size, story.fps, upper=story.upper_captions)
    sp = plan.shots[index]
    os.makedirs(os.path.join(story.out, "shots"), exist_ok=True)
    path = os.path.join(story.out, "shots", f"{index + 1:02d}-{sp.shot.name}.mp4")
    pipe = _ffmpeg_writer(path, story.size, story.fps)
    stats = {"shot": sp.shot.name, "framing": sp.shot.framing, "frames": sp.frames, "start": round(sp.start, 3),
             "end": round(sp.end, 3), "motion": [], "caption_blocked": 0, "clamped": 0, "faces": []}
    prev = None
    t0 = time.time()
    if plan.chunks:
        comp.caption_spots(sp, plan, cap)
    for f in range(sp.frames):
        rgb, info = comp.frame(sp, f)
        thumb = np.asarray(Image.fromarray(rgb).convert("L").resize((max(1, story.size[0] // 8), max(1, story.size[1] // 8)), Image.BILINEAR), dtype=np.float32)
        stats["motion"].append(0.0 if prev is None else round(float(np.mean(np.abs(thumb - prev))), 4))
        prev = thumb
        out = fin(rgb, sp.f0 + f)
        if plan.chunks:
            out, ci = cap.burn(out, plan.chunks, (sp.f0 + f) / story.fps, sp.f0 + f, info["keep"], key=sp.index)
            if ci and not ci["clear"]:
                stats["caption_blocked"] += 1
        stats["clamped"] += int(info["clamped"])
        stats["faces"].append(info["faces"])
        pipe.stdin.write(out.tobytes())
    pipe.stdin.close()
    pipe.wait()
    stats["seconds_to_render"] = round(time.time() - t0, 1)
    return stats


def still(story, plan, index, at: float = 0.55, comp=None, fin=None, cap=None):
    """One finished frame from a shot, captions on: the contact-sheet still."""
    comp = comp or Compositor(story, plan)
    fin = fin or Finisher(story.size, story.fps, **story.finish)
    cap = cap or Captioner(story.size, story.fps, upper=story.upper_captions)
    sp = plan.shots[index]
    f = min(sp.frames - 1, max(0, int(sp.frames * at)))
    rgb, info = comp.frame(sp, f)
    out = fin(rgb, sp.f0 + f)
    if plan.chunks:
        comp.caption_spots(sp, plan, cap)
        out, _ = cap.burn(out, plan.chunks, (sp.f0 + f) / story.fps, sp.f0 + f + 10, info["keep"], key=sp.index)
    return Image.fromarray(out), info


def contact_sheet(story, plan, stills, path, cols: int = 4):
    from .captions import FONT
    from PIL import ImageFont
    W, H = story.size
    tw = 300
    th = int(tw * H / W)
    pad = 44
    rows = math.ceil(len(stills) / cols)
    sheet = Image.new("RGB", (cols * (tw + 16) + 16, rows * (th + pad + 16) + 70), (24, 18, 15))
    dr = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype(FONT, 17)
        fb = ImageFont.truetype(FONT, 26)
        f.set_variation_by_axes([500, 100])
        fb.set_variation_by_axes([700, 100])
    except Exception:
        f = fb = None
    dr.text((16, 18), f"{story.title}  ·  {plan.total:.1f} s  ·  {len(plan.shots)} shots  ·  {plan.timing}", fill=(255, 226, 26), font=fb)
    for i, (img, sp) in enumerate(zip(stills, plan.shots)):
        x = 16 + (i % cols) * (tw + 16)
        y = 70 + (i // cols) * (th + pad + 16)
        sheet.paste(img.resize((tw, th), Image.LANCZOS), (x, y))
        words = " ".join(w["word"] for w in plan.words[sp.shot.words[0]:sp.shot.words[1] + 1]) if sp.shot.words else ""
        dr.text((x, y + th + 4), f"{i + 1}. {sp.shot.framing}  {sp.start:.1f}-{sp.end:.1f}s", fill=(240, 230, 210), font=f)
        dr.text((x, y + th + 22), (words[:34] + "...") if len(words) > 37 else words, fill=(170, 160, 150), font=f)
    sheet.save(path)
    return path


def render(story, jobs: int = 1, story_path: str | None = None, only=None):
    """Full render: shots, concat, sound, final.mp4 and report.json in story.out."""
    plan = Plan(story)
    os.makedirs(story.out, exist_ok=True)
    prune_cache(story)
    idx = [i for i in range(len(plan.shots)) if not only or plan.shots[i].shot.name in only or str(i + 1) in only]
    if jobs > 1 and story_path:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=jobs) as ex:
            stats = list(ex.map(_worker, [story_path] * len(idx), idx))
    else:
        comp, fin, cap = Compositor(story, plan), Finisher(story.size, story.fps, **story.finish), Captioner(story.size, story.fps, upper=story.upper_captions)
        stats = [render_shot(story, plan, i, comp, fin, cap) for i in idx]
    report = {"plan": plan.summary(), "shots": stats}
    if only:
        json.dump(report, open(os.path.join(story.out, "report-partial.json"), "w"), indent=1)
        return report
    lst = os.path.join(story.out, "shots", "list.txt")
    with open(lst, "w") as fh:
        for i, sp in enumerate(plan.shots):
            fh.write(f"file '{i + 1:02d}-{sp.shot.name}.mp4'\n")
    video = os.path.join(story.out, "video.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", video], check=True)
    final = os.path.join(story.out, "final.mp4")
    audio = None
    if story.voice or story.sfx_pack or story.synth_sfx or story.music:
        pack = sound.classify(story.sfx_pack) if story.sfx_pack else None
        placed = sound.place(plan.sfx, pack, synthesize=story.synth_sfx, seed=story.seed)
        audio = sound.mix(plan.total, placed, story.voice, os.path.join(story.out, "mix.wav"), music=story.music, music_db=story.music_db)
        report["sound"] = [{"kind": k, "impact": round(t, 2), "start": round(s, 3)} for s, _, k, t in placed]
    if audio:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                        "-b:a", "192k", "-shortest", "-movflags", "+faststart", final], check=True)
    else:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-c", "copy", "-movflags", "+faststart", final], check=True)
    report["final"] = final
    json.dump(report, open(os.path.join(story.out, "report.json"), "w"), indent=1)
    return report


def _worker(story_path, index):
    story = load_story(story_path)
    plan = Plan(story)
    return render_shot(story, plan, index)
