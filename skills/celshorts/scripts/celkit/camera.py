"""celkit camera: never still. Push-ins, drifts, orbits around a set, punch-ins on reveals.

A Cam is keyed over the shot (u = 0..1). Positions are in set coordinates at depth 1, zoom 1 shows
1080 du across the short side of the frame. Every camera also creeps a little on its own, so no
frame is ever perfectly still, and the renderer clamps it so it never shows past the set's edge.
"""
from __future__ import annotations

import math

from .core import chain, rotate, scale, translate
from .rig import snap


def _ease(u):
    return u * u * (3 - 2 * u)


class Cam:
    def __init__(self, keys, punch=None, creep=(10.0, 0.012)):
        """keys: [(u, x, y, zoom, rot)] with u in 0..1. punch: (u, zoom multiplier) for a punch-in.
        creep: (px drift over the shot, extra zoom over the shot) added so the frame always moves."""
        self.keys = sorted(keys)
        self.punch = punch
        self.creep = creep

    @classmethod
    def push(cls, x, y, z0=1.0, z1=1.1, rot=0.0):
        return cls([(0, x, y, z0, rot), (1, x, y - 10 * (z1 - z0) * 40, z1, rot)])

    @classmethod
    def pull(cls, x, y, z0=1.2, z1=1.05, rot=0.0):
        return cls([(0, x, y, z0, rot), (1, x, y, z1, rot)])

    @classmethod
    def drift(cls, x0, y0, x1, y1, zoom=1.0, rot0=0.0, rot1=0.0, z1=None):
        return cls([(0, x0, y0, zoom, rot0), (1, x1, y1, z1 or zoom * 1.03, rot1)])

    @classmethod
    def orbit(cls, x, y, zoom=1.0, side=1, amount=140.0, rot=1.6):
        """A lateral move around the subject: parallax layers slide past each other."""
        return cls([(0, x - side * amount / 2, y, zoom, -side * rot), (1, x + side * amount / 2, y - 12, zoom * 1.04, side * rot)])

    @classmethod
    def punch_in(cls, x, y, z0=1.0, z1=1.35, at=0.45, x1=None, y1=None):
        """Drift, then snap in on a reveal with a spring overshoot. at: u (0..1) or a word, "w:coin"."""
        return cls([(0, x, y, z0, 0.0), (1, x1 if x1 is not None else x, y1 if y1 is not None else y, z0 * 1.02, 0.0)], punch=(at, z1 / z0))

    def at(self, u: float, seconds: float, punch=None):
        """Camera at u (0..1 through the shot). punch overrides self.punch with a resolved (u, mult);
        the renderer passes it when the punch was given as a word, punch=("w:coin", 1.3)."""
        k = self.keys
        if u <= k[0][0]:
            a = b = k[0]
            w = 0.0
        elif u >= k[-1][0]:
            a = b = k[-1]
            w = 0.0
        else:
            i = max(j for j in range(len(k)) if k[j][0] <= u)
            a, b = k[i], k[i + 1]
            w = _ease((u - a[0]) / max(1e-9, b[0] - a[0]))
        x = a[1] + (b[1] - a[1]) * w
        y = a[2] + (b[2] - a[2]) * w
        z = a[3] * (b[3] / a[3]) ** w
        rot = a[4] + (b[4] - a[4]) * w
        cx, cz = self.creep
        x += cx * (u - 0.5)
        z *= 1 + cz * u
        pk = punch if punch is not None else self.punch
        if pk and not isinstance(pk[0], str):
            pu, pm = pk
            dt = (u - pu) * seconds
            m = 1.0 if dt < 0 else snap(1.0, pm, dt, overshoot=0.12, hz=3.0, decay=0.09)
            z *= m
        return {"x": x, "y": y, "zoom": z, "rot": rot}


def view(cam: dict, depth: float, size, origin=(0.0, 0.0), extra=(0.0, 0.0, 1.0)):
    """Affine from set du (at `depth`) to output pixels. extra = (screen dx, screen dy, zoom mult) for whips."""
    W, H = size
    base = min(W, H) / 1080.0
    ox, oy = origin
    cx = ox + (cam["x"] - ox) * depth
    cy = oy + (cam["y"] - oy) * depth
    z = (cam["zoom"] * extra[2]) ** depth * base
    return chain(translate(W / 2 + extra[0] * depth, H / 2 + extra[1] * depth), rotate(cam["rot"]), scale(z), translate(-cx, -cy))


def clamp(cam: dict, bounds, size, origin=(0.0, 0.0)):
    """Move and zoom the camera so every solid layer covers the frame. bounds = [(depth, x0, y0, x1, y1)].
    Returns the clamped camera and whether it had to change."""
    W, H = size
    base = min(W, H) / 1080.0
    c = dict(cam)
    changed = False
    rad = math.radians(abs(c["rot"]))
    vw = W * math.cos(rad) + H * math.sin(rad)
    vh = W * math.sin(rad) + H * math.cos(rad)
    for (p, x0, y0, x1, y1) in bounds:
        need = max(vw / (base * max(x1 - x0, 1e-6)), vh / (base * max(y1 - y0, 1e-6)))
        zmin = need ** (1.0 / p) if p > 0 else need
        if c["zoom"] < zmin:
            c["zoom"], changed = zmin * 1.001, True
    ox, oy = origin
    for (p, x0, y0, x1, y1) in bounds:
        z = c["zoom"] ** p * base
        hw, hh = vw / 2 / z, vh / 2 / z
        for key, lo, hi, o in (("x", x0 + hw, x1 - hw, ox), ("y", y0 + hh, y1 - hh, oy)):
            v = o + (c[key] - o) * p
            if v < lo:
                c[key], changed = o + (lo - o) / p, True
            elif v > hi:
                c[key], changed = o + (hi - o) / p, True
    return c, changed
