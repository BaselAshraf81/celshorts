"""celkit rig: jointed cut-out characters, acting presets and spring-snapped poses.

A Char is a tree of parts. Each part is drawn in its own coordinates with its pivot at (0, 0) and
hangs on its parent at `at`. Variants are separate drawings of the same part: one head per
expression, one hand per pose, an arm drawn raised. Anything that changes the outline is a variant;
the rig only rotates, slides and squashes parts.

Standard part names the acting presets know: body, collar, head, arm_l, arm_r, hand_l, hand_r.
Angles are degrees clockwise. "out" angles on arms swing the arm away from the body on its side.
"""
from __future__ import annotations

import math

from .core import chain, rotate, rng, scale, translate


class Part:
    def __init__(self, name, fn, parent=None, at=(0.0, 0.0), z=0, tags=(), variants=("default",), side=0):
        self.name, self.fn, self.parent, self.at, self.z = name, fn, parent, tuple(at), z
        self.tags, self.variants, self.side = set(tags), list(variants), side


class Char:
    """A character. lead=True: full detail and at least five heads. Extras can be one drawing that breathes."""

    def __init__(self, name: str, palette, lead: bool = True, height: float = 1000.0, acts: dict | None = None):
        self.name, self.pal, self.lead, self.height = name, palette, lead, height
        self.face = (0.0, -0.18 * height)  # middle of the face in head coordinates; set it after drawing the head
        self.parts: dict[str, Part] = {}
        self.acts = dict(ACTS)
        self.acts.update(acts or {})

    def part(self, name, parent=None, at=(0.0, 0.0), z=0, tags=(), variants=("default",), side=0):
        """Decorator: @hero.part('head', parent='collar', at=(0, -40), z=10, tags=['face'], variants=[...])
        def head(d, v): ...   (draw in part coordinates, pivot at 0, 0; v is the variant name)"""
        def deco(fn):
            self.parts[name] = Part(name, fn, parent, at, z, tags, variants, side)
            return fn
        return deco

    def heads(self):
        p = self.parts.get("head")
        return p.variants if p else []


# ---------------------------------------------------------------- acting presets
# Each preset: joint targets {part: {angle, dx, dy, sx, sy, out, variant}} plus "breath" (amp, hz),
# "chuckle" (bob px), "drop" (let go of held props). Values were chosen to read at a glance:
ACTS = {
    "calm": {"head": {"variant": "neutral"}, "breath": (0.012, 0.28)},
    "talk": {"head": {"variant": "neutral+talk", "angle": 2}, "breath": (0.014, 0.35)},
    "smug": {"head": {"variant": "smug", "angle": -9, "dy": -8}, "body": {"angle": -2}, "chuckle": 4.0, "breath": (0.012, 0.3)},
    "joy": {"head": {"variant": "joy", "angle": -5, "dy": -10}, "body": {"sy": 1.02}, "arm_l": {"out": 35}, "arm_r": {"out": 35},
            "hand_l": {"variant": "open"}, "hand_r": {"variant": "open"}, "chuckle": 6.0, "breath": (0.02, 0.9)},
    "shock": {"head": {"variant": "shock", "angle": -12, "dy": -16}, "body": {"angle": -6, "dx": -26},
              "arm_l": {"out": 62}, "arm_r": {"out": 62}, "hand_l": {"variant": "open"}, "hand_r": {"variant": "open"},
              "drop": True, "breath": (0.022, 1.6)},
    "fear": {"head": {"variant": "fear", "angle": 6, "dy": 8}, "body": {"angle": 4, "dx": -14, "sy": 0.98},
             "arm_l": {"out": 20}, "arm_r": {"out": 20}, "hand_l": {"variant": "open"}, "hand_r": {"variant": "open"}, "breath": (0.02, 1.8)},
    "anger": {"head": {"variant": "anger", "angle": 6, "dx": 14}, "body": {"angle": 4, "dx": 8},
              "arm_r": {"out": 150, "variant": "up"}, "hand_r": {"variant": "fist"}, "hand_l": {"variant": "fist"}, "breath": (0.04, 1.1)},
    "grief": {"head": {"variant": "grief", "angle": 16, "dy": 12}, "collar": {"dy": 16}, "body": {"angle": 3, "sy": 0.985},
              "arm_l": {"out": -4}, "arm_r": {"out": -4}, "breath": (0.01, 0.18), "slow": True},
}


# ---------------------------------------------------------------- springs
def snap(old: float, new: float, t: float, overshoot: float = 0.2, hz: float = 3.2, decay: float = 0.11) -> float:
    """A pose change: jumps to the target in one frame, overshooting by `overshoot`, then rings out."""
    if t < 0:
        return old
    return new + (new - old) * overshoot * math.exp(-t / decay) * math.cos(2 * math.pi * hz * t)


def glide(old: float, new: float, t: float, dur: float = 1.2) -> float:
    """A slow change (grief): eases over `dur` seconds without overshoot."""
    if t <= 0:
        return old
    u = min(1.0, t / dur)
    u = u * u * (3 - 2 * u)
    return old + (new - old) * u


CHANNELS = ("angle", "dx", "dy", "sx", "sy", "out")
DEFAULT = {"angle": 0.0, "dx": 0.0, "dy": 0.0, "sx": 1.0, "sy": 1.0, "out": 0.0}


class Performance:
    """One actor's acting in one shot: a list of (seconds, act or {part: {...}}) cues, plus life."""

    def __init__(self, char: Char, cues, seed_key: str = "", cadence: bool = True, start_act: str | None = None):
        self.char = char
        self.cues = sorted(cues, key=lambda c: c[0])
        if start_act and (not self.cues or self.cues[0][0] > 0):
            self.cues.insert(0, (0.0, start_act))
        if not self.cues:
            self.cues = [(0.0, "calm")]
        self.key = seed_key
        self.cadence = cadence
        self._face_track = None

    def _targets(self, act):
        spec = self.char.acts.get(act, {}) if isinstance(act, str) else act
        return spec

    def state(self, t: float):
        """Pose at time t (seconds into the shot): {part: dict(channels + variant)}, plus extras."""
        pose = {name: dict(DEFAULT, variant=None) for name in self.char.parts}
        prev_vals = {name: dict(DEFAULT) for name in self.char.parts}
        cur_vals = {name: dict(DEFAULT) for name in self.char.parts}
        variants = {name: None for name in self.char.parts}
        breath, chuckle, slow, drop_at = (0.012, 0.28), 0.0, False, None
        change_t = {name: -1e9 for name in self.char.parts}
        active_since = 0.0
        for (ct, act) in self.cues:
            if ct > t:
                break
            spec = self._targets(act)
            for name in self.char.parts:
                prev_vals[name] = self._value_at(prev_vals[name], cur_vals[name], t_change=change_t[name], t_now=ct, slow=slow)
                target = dict(DEFAULT)
                target.update({k: v for k, v in spec.get(name, {}).items() if k in CHANNELS})
                cur_vals[name] = target
                change_t[name] = ct
                if "variant" in spec.get(name, {}):
                    variants[name] = spec[name]["variant"]
                elif name in ("hand_l", "hand_r", "arm_l", "arm_r") and isinstance(act, str):
                    variants[name] = None
            breath = spec.get("breath", breath)
            chuckle = spec.get("chuckle", 0.0)
            slow = spec.get("slow", False)
            if spec.get("drop") and drop_at is None:
                drop_at = ct
            active_since = ct
        for name in self.char.parts:
            v = self._value_at(prev_vals[name], cur_vals[name], change_t[name], t, slow)
            pose[name].update(v)
            pose[name]["variant"] = variants[name]
        # breathing and the silent chuckle
        amp, hz = breath
        ph = rng(self.key, self.char.name, "breath").uniform(0, 6.28)
        if "body" in pose:
            pose["body"]["sy"] *= 1 + amp * math.sin(2 * math.pi * hz * t + ph)
        if chuckle and "head" in pose:
            u = (t - active_since) % 1.3
            if u < 0.55:
                bob = abs(math.sin(2 * math.pi * 4.5 * u)) * chuckle
                pose["head"]["dy"] += -bob
                if "collar" in pose:
                    pose["collar"]["dy"] += -bob * 0.6
        if "head" in pose:
            pose["head"]["variant"] = self.face(t, pose["head"]["variant"])
        return pose, {"drop_at": drop_at}

    @staticmethod
    def _value_at(old, new, t_change, t_now, slow):
        out = {}
        for k in CHANNELS:
            dt = t_now - t_change
            out[k] = glide(old[k], new[k], dt) if slow else snap(old[k], new[k], dt)
        return out

    # ---- faces change every 0.3 to 0.8 s while on screen
    def face(self, t: float, base: str | None):
        heads = self.char.heads()
        if not heads:
            return base
        track = self._faces()
        cur = None
        for (ft, fv) in track:
            if ft <= t:
                cur = fv
        return cur or base or heads[0]

    def _faces(self):
        if self._face_track is not None:
            return self._face_track
        heads = set(self.char.heads())
        r = rng(self.key, self.char.name, "faces")
        base_track = []
        for ct, act in self.cues:
            spec = self._targets(act)
            v = spec.get("head", {}).get("variant")
            if v:
                base_track.append((ct, v))
        if not base_track:
            base_track = [(0.0, "neutral")]
        track = []
        end = max(c[0] for c in self.cues) + 30.0
        for i, (ct, v) in enumerate(base_track):
            nxt = base_track[i + 1][0] if i + 1 < len(base_track) else end
            track.append((ct, v))
            if not self.cadence:
                continue
            expr = v.split("+")[0]
            mods = [m for m in ("look_r", "look_l", "look_down", "talk") if f"{expr}+{m}" in heads]
            options = (["blink"] if "blink" in heads and expr not in ("shock", "fear", "blink") else []) + [f"{expr}+{m}" for m in mods]
            tt = ct + r.uniform(0.45, 0.75)
            k = 0
            while options:
                alt = options[k % len(options)]
                hold = 0.1 if alt == "blink" else r.uniform(0.35, 0.6)
                room = nxt - 0.12 - tt   # never run a glance into the next cue: shorten it, or blink instead
                if hold > room:
                    if alt != "blink" and room >= 0.25:
                        hold = room
                    elif "blink" in options and room >= 0.1:
                        alt, hold = "blink", 0.1
                    else:
                        break
                track.append((tt, alt))
                track.append((tt + hold, v))
                tt += hold + r.uniform(0.35, 0.7)
                k += 1
        self._face_track = sorted(track, key=lambda x: x[0])
        return self._face_track


def world_transforms(char: Char, pose: dict, root):
    """{part: affine} for one frame. root is the actor's placement transform."""
    out = {}

    def tf(name):
        if name in out:
            return out[name]
        p = char.parts[name]
        j = pose.get(name, DEFAULT)
        ang = j.get("angle", 0.0) + (-p.side * j.get("out", 0.0) if p.side else 0.0)
        local = chain(translate(*p.at), translate(j.get("dx", 0.0), j.get("dy", 0.0)), rotate(ang), scale(j.get("sx", 1.0), j.get("sy", 1.0)))
        m = chain(tf(p.parent), local) if p.parent else chain(root, local)
        out[name] = m
        return m

    for name in char.parts:
        tf(name)
    return out
