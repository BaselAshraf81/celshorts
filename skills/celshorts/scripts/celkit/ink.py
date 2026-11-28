"""celkit ink: the one ink function, hand-cut fills, and the Drawing they live in.

Units: a Drawing is in design units (du). At camera zoom 1 one du is one output pixel on a frame
whose short side is 1080. Widths, wobble and sample spacing are given in OUTPUT pixels and converted
with d.px(), so a close-up redrawn at zoom 2 keeps its 3 to 5 px dip-pen line.
"""
from __future__ import annotations

import math
from contextlib import contextmanager

import numpy as np

from .core import INK, INK_RED, Noise1D, arclen, catmull_rom, normals, resample, rng, signed_area

LINE_SCALE = [1.0]  # output short side / 1080, set by the renderer


class Shape:
    __slots__ = ("polys", "color", "opacity", "kind", "clip", "box")

    def __init__(self, polys, color, opacity, kind, clip=None, box=None):
        self.polys = polys
        self.color = color
        self.opacity = opacity
        self.kind = kind
        self.clip = clip
        if box is None:
            allp = np.vstack(polys)
            box = (allp[:, 0].min(), allp[:, 1].min(), allp[:, 0].max(), allp[:, 1].max())
        self.box = box


def shape_box(s):
    """(x0, y0, x1, y1) of a shape cut to its clip polygons, or None when nothing can show."""
    x0, y0, x1, y1 = s.box
    for c in s.clip or []:
        x0, y0 = max(x0, c[:, 0].min()), max(y0, c[:, 1].min())
        x1, y1 = min(x1, c[:, 0].max()), min(y1, c[:, 1].max())
    return (x0, y0, x1, y1) if x1 > x0 and y1 > y0 else None


def _ccw(p):
    x, y = p[:, 0], p[:, 1]
    a = float(np.dot(x[:-1], y[1:]) - np.dot(x[1:], y[:-1]) + x[-1] * y[0] - x[0] * y[-1])
    return p if a >= 0 else p[::-1]


def _strips(C, L, R, max_turn=150.0):
    """The stroke between its left and right edges as a few simple polygons, all counter-clockwise.
    A strip ends where the inner edge folds back on a tight bend (that segment becomes its own quad)
    or after 150 degrees of turning, so no polygon crosses itself. The union is the stroke under the
    nonzero rule (SVG) and under the even-odd fill of the builtin rasteriser."""
    n = len(C) - 1
    if n < 1:
        return []
    dC = C[1:] - C[:-1]
    fold = (np.einsum("ij,ij->i", L[1:] - L[:-1], dC) <= 0) | (np.einsum("ij,ij->i", R[1:] - R[:-1], dC) <= 0)
    ang = np.unwrap(np.arctan2(dC[:, 1], dC[:, 0]))
    if not fold.any() and np.degrees(np.abs(np.diff(ang)).sum()) <= max_turn:
        return [_ccw(np.concatenate([L, R[::-1]]))]  # the usual case: one simple polygon
    out, a, acc = [], None, 0.0
    for i in range(n):
        if fold[i]:
            if a is not None:
                out.append(_ccw(np.concatenate([L[a:i + 1], R[a:i + 1][::-1]])))
                a = None
            out.append(_ccw(np.array([L[i], L[i + 1], R[i + 1], R[i]])))
            continue
        if a is None:
            a, acc = i, 0.0
        elif i > a:
            acc += abs(math.degrees(ang[i] - ang[i - 1]))
            if acc > max_turn:
                out.append(_ccw(np.concatenate([L[a:i + 1], R[a:i + 1][::-1]])))
                a, acc = i, 0.0
    if a is not None:
        out.append(_ccw(np.concatenate([L[a:n + 1], R[a:n + 1][::-1]])))
    return out


class Drawing:
    """A list of filled polygons in design units. Nothing here is an SVG stroke."""

    def __init__(self, palette, ppu: float = 1.0, name: str = "drawing"):
        self.pal = palette
        self.ppu = float(ppu)
        self.name = name
        self.shapes: list[Shape] = []
        self._ns = (name, "_")
        self._k = 0
        self._clip = None
        self._warps = []
        self.anchors = {}   # named points a prop can hang on: d.anchors["pinch"] = (x, y)
        self.corner = None  # turn angle (degrees) above which outlines keep a sharp corner; sets get 50
        self.view = None    # (x0, y0, x1, y1): skip marks outside it (set by the renderer for set layers)
        self.glows = []     # soft halos for moons and lamps, see stage.moon

    # ---- seeding: every body part reseeds, so it redraws identically in every variant
    @contextmanager
    def part(self, *names):
        """Reseed for one body part. Draw the same part with the same names in every variant."""
        prev, prevk = self._ns, self._k
        self._ns, self._k = (self.name,) + tuple(names), 0
        try:
            yield self
        finally:
            self._ns, self._k = prev, prevk

    def r(self):
        self._k += 1
        return rng(*self._ns, self._k)

    def px(self, v: float) -> float:
        """Output pixels to design units at this drawing's zoom."""
        return v * LINE_SCALE[0] / self.ppu

    # ---- clipping and warps
    @contextmanager
    def clipped(self, poly):
        """Everything drawn inside is cut to `poly` (patterns on cloth, shadow sides of a wall)."""
        prev = self._clip
        P = self._warp(np.asarray(poly, dtype=float))
        self._clip = (prev or []) + [P]
        try:
            yield self
        finally:
            self._clip = prev

    @contextmanager
    def warped(self, fn):
        """fn(points Nx2) -> points. Applied to everything drawn inside (the jaw-drop warp)."""
        self._warps.append(fn)
        try:
            yield self
        finally:
            self._warps.pop()

    def _warp(self, P):
        for fn in reversed(self._warps):
            P = np.asarray(fn(P), dtype=float)
        return P

    def add(self, polys, color: str, opacity: float = 1.0, kind: str = "shape", box=None):
        col = color if color in (INK, INK_RED) else self.pal[color]
        polys = [np.asarray(p, dtype=float) for p in polys if len(p) >= 3]
        if polys:
            self.shapes.append(Shape(polys, col, float(opacity), kind, self._clip, box))

    def extend(self, other: "Drawing"):
        self.shapes.extend(other.shapes)

    def bounds(self):
        """Box around everything that can show: a clipped shape counts only inside its clips (and the view)."""
        boxes = [b for b in (shape_box(s) for s in self.shapes) if b]
        if not boxes:
            return (0.0, 0.0, 1.0, 1.0)
        x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
        x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
        if self.view is not None:
            v = self.view
            x0, y0, x1, y1 = max(x0, v[0]), max(y0, v[1]), min(x1, v[2]), min(y1, v[3])
            if x1 <= x0 or y1 <= y0:
                return (v[0], v[1], v[0] + 1.0, v[1] + 1.0)
        return (x0, y0, x1, y1)

    def _culled(self, P, margin_px: float) -> bool:
        """True when pts lie wholly outside the view (randomness is drawn before asking, so culling
        never changes the marks that do show)."""
        if self.view is None or self._warps or len(P) == 0:
            return False
        m = self.px(margin_px)
        v = self.view
        return bool(P[:, 0].max() < v[0] - m or P[:, 0].min() > v[2] + m or P[:, 1].max() < v[1] - m or P[:, 1].min() > v[3] + m)

    # ---- fills
    def fill(self, pts, color: str, jitter: float = 0.9, grow: float = 1.0, smooth: bool = True, opacity: float = 1.0, corner="auto"):
        """Flat colour inside a closed outline. The edge is jittered (px) so it looks hand-cut, and
        grown (px) so the paint tucks under the ink line the way paint on the back of a cel does."""
        P = np.asarray(pts, dtype=float)
        if self._culled(P, jitter + grow + 4):
            if jitter > 0:
                self.r()
            return P
        corner = self.corner if corner == "auto" else corner
        P = catmull_rom(P, self.px(3.0), closed=True, corner=corner) if smooth and len(P) >= 3 else resample(P, self.px(3.0), closed=True)
        P = self._warp(P)
        if len(P) > 3:
            N = normals(P, closed=True) * (-1.0 if signed_area(P) > 0 else 1.0)
            off = np.full(len(P), self.px(grow))
            if jitter > 0:
                s = arclen(np.vstack([P, P[:1]]))[:-1]
                off = off + Noise1D(self.r())(s / self.px(38.0)) * self.px(jitter)
            P = P + N * off[:, None]
        self.add([P], color, opacity, "fill")
        return P

    def poly(self, pts, color: str, opacity: float = 1.0):
        """An exact polygon, no smoothing or jitter (light splits, big set masses)."""
        P = np.asarray(pts, dtype=float)
        if not self._culled(P, 2):
            self.add([self._warp(P)], color, opacity, "fill")

    # ---- the ink function
    def ink(self, pts, w: float = 4.0, closed: bool = False, taper=(0.22, 0.32), pressure=None,
            wobble: float = 0.5, color: str = INK, opacity: float = 1.0, mod: float = 0.2, kind: str = "ink", corner="auto"):
        """Variable-width dip-pen stroke through pts: Catmull-Rom smoothing, pressure swell,
        pointed ends, slight wobble. w is the peak width in output px (3 to 5 for contours).
        pressure: None (swell in the middle), 'flick' (heavy start, long taper), 'press' (heavy end),
        or a list of widths 0..1 spread along the stroke. Returns the centre line."""
        r = self.r()
        P = np.asarray(pts, dtype=float)
        if len(P) < 2 or self._culled(P, w + wobble + 4):
            return P
        C = catmull_rom(P, self.px(2.2), closed=closed, corner=self.corner if corner == "auto" else corner)
        if closed:
            C = np.vstack([C, C[:1]])
        C = self._warp(C)
        s = arclen(C)
        L = s[-1]
        if L <= 1e-9:
            return C
        nz_w, nz_p = Noise1D(r), Noise1D(r)
        Lpx = L / self.px(1.0)
        width = np.full(len(C), 1.0)
        if not closed:
            tin = min(max(taper[0] * Lpx, 3.0), 46.0) / Lpx
            tout = min(max(taper[1] * Lpx, 4.0), 70.0) / Lpx
            if pressure == "flick":
                tin, tout = min(tin, 0.06), max(tout, 0.55)
            elif pressure == "press":
                tin, tout = max(tin, 0.55), min(tout, 0.08)
            u = s / L
            a = np.clip(u / max(tin, 1e-6), 0, 1) ** 0.55
            b = np.clip((1 - u) / max(tout, 1e-6), 0, 1) ** 0.75
            width = a * b
            if isinstance(pressure, (list, tuple)):
                width = width * np.interp(u, np.linspace(0, 1, len(pressure)), pressure)
        width = width * (1 + mod * nz_p(s / self.px(42.0)))
        half = np.clip(width, 0, None) * self.px(w) * 0.5
        N = normals(C)
        if wobble > 0:
            C = C + N * (nz_w(s / self.px(64.0)) * self.px(wobble))[:, None]
        Lft, Rgt = C + N * half[:, None], C - N * half[:, None]
        both = np.concatenate([Lft, Rgt])
        box = (both[:, 0].min(), both[:, 1].min(), both[:, 0].max(), both[:, 1].max())
        self.add(_strips(C, Lft, Rgt), color, opacity, kind, box)
        return C

    def fine(self, pts, w: float = 1.6, opacity: float = 0.78, **kw):
        """The finest strokes: dark red, slightly see-through."""
        kw.setdefault("wobble", 0.35)
        return self.ink(pts, w=w, color=INK_RED, opacity=opacity, kind="fine", **kw)

    def contour(self, pts, w: float = 4.2, strokes: int = 3, **kw):
        """Ink a closed outline the way an inker does: 2 or 3 strokes that meet with small overlaps."""
        r = self.r()
        corner = kw.pop("corner", "auto")
        corner = self.corner if corner == "auto" else corner
        C = catmull_rom(np.asarray(pts, dtype=float), self.px(2.2), closed=True, corner=corner)
        n = len(C)
        if n < 6 or strokes < 2:
            return self.ink(pts, w=w, closed=True, corner=corner, **kw)
        start = r.randrange(n)
        cuts = sorted((start + int(n * k / strokes + r.uniform(-0.08, 0.08) * n / strokes)) % n for k in range(strokes))
        over = max(3, int(self.px(12.0) / max(self.px(2.2), 1e-9)))
        kw.setdefault("taper", (0.06, 0.08))
        for k in range(strokes):
            a = cuts[k]
            b = cuts[(k + 1) % strokes]
            length = (b - a) % n or n
            idx = [(a + j) % n for j in range(-over // 2, length + over - over // 2 + 1)]
            self.ink(C[idx], w=w, corner=None, **kw)

    def dot(self, x: float, y: float, rad: float = 1.6, color: str = INK, opacity: float = 1.0):
        """A small round mark; rad in output px."""
        r = self.r()
        if self._culled(np.array([[x, y]]), rad + 2):
            return
        rr = self.px(rad)
        n = 9
        ph = r.uniform(0, 6.283)
        pts = [(x + rr * (1 + r.uniform(-0.18, 0.18)) * math.cos(ph + 6.283 * k / n),
                y + rr * (1 + r.uniform(-0.18, 0.18)) * math.sin(ph + 6.283 * k / n)) for k in range(n)]
        self.add([self._warp(np.array(pts))], color, opacity, "ink")

    def tick(self, x: float, y: float, angle: float, length: float = 7.0, w: float = 2.2, bend: float = 0.25,
             color: str = INK, opacity: float = 1.0):
        """One short tapered mark (length and w in output px, angle in degrees)."""
        r = self.r()
        L = self.px(length) * r.uniform(0.75, 1.2)
        a = math.radians(angle + r.uniform(-12, 12))
        dx, dy = math.cos(a) * L, math.sin(a) * L
        bx, by = -dy * bend * r.uniform(-1, 1), dx * bend * r.uniform(-1, 1)
        pts = [(x - dx / 2, y - dy / 2), (x + bx * 0.5, y + by * 0.5), (x + dx / 2, y + dy / 2)]
        return self.ink(pts, w=w, taper=(0.3, 0.55), wobble=0.0, color=color, opacity=opacity, mod=0.1)
