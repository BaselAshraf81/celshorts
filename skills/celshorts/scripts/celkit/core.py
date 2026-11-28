"""celkit core: seeds, geometry, colour and the locked palette.

Everything that looks random comes from rng(*names), which hashes the names with the project seed.
Each body part asks for its own named stream, so it redraws identically on every frame and in every
expression variant, whatever order things are drawn in. That is what stops shimmer.
"""
from __future__ import annotations

import colorsys
import hashlib
import math
import random

import numpy as np

# ---------------------------------------------------------------- seeds
_SEED = [7]


def set_seed(seed: int) -> None:
    """Set the project seed. A new seed gives a new hand on the same drawings."""
    _SEED[0] = int(seed)


def rng(*names) -> random.Random:
    """A random stream named by what it draws, for example rng('baron', 'head', 'outline')."""
    key = "/".join(str(n) for n in names) + "#" + str(_SEED[0])
    return random.Random(int.from_bytes(hashlib.blake2b(key.encode(), digest_size=8).digest(), "little"))


_TABLE = np.random.default_rng(20240607).uniform(-1.0, 1.0, 1 << 20)


class Noise1D:
    """Smooth value noise in [-1, 1]. noise(x) has one random value per unit of x.
    Each noise reads a shared random table from its own random offset, so making one costs nothing."""

    def __init__(self, r: random.Random, n: int = 1024):
        self.off = r.randrange(len(_TABLE) - n - 2)
        self.n = n

    def __call__(self, x):
        x = np.asarray(x, dtype=float)
        i = np.floor(x).astype(int)
        f = x - i
        i = i % self.n + self.off
        a = _TABLE[i]
        b = _TABLE[i + 1]
        f = f * f * (3 - 2 * f)
        return a + (b - a) * f


# ---------------------------------------------------------------- geometry
def dist(a, b) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


def lerp(a, b, t):
    return a + (b - a) * t


def _lerp2(p, q, t):
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


def _turns(P: np.ndarray, closed: bool) -> np.ndarray:
    """Turn angle in degrees at each vertex (0 = straight on). Open ends get 0."""
    a, b = np.roll(P, 1, axis=0), np.roll(P, -1, axis=0)
    u, v = P - a, b - P
    cos = np.sum(u * v, axis=1) / np.maximum(np.hypot(*u.T) * np.hypot(*v.T), 1e-12)
    out = np.degrees(np.arccos(np.clip(cos, -1, 1)))
    if not closed:
        out[0] = out[-1] = 0.0
    return out


def catmull_rom(pts, spacing: float, closed: bool = False, alpha: float = 0.5, corner: float | None = None) -> np.ndarray:
    """Centripetal Catmull-Rom curve through pts, sampled about every `spacing` units.
    corner: a vertex where the outline turns more than this many degrees (a rectangle turns 90) stays
    sharp. Sets use 80, so walls, windows and roofs keep their corners; characters use None (all smooth)."""
    A = np.asarray(pts, dtype=float).reshape(-1, 2)
    if len(A) >= 3 and corner:
        keep = np.ones(len(A), dtype=bool)
        keep[1:] = np.hypot(*np.diff(A, axis=0).T) > 1e-9
        A = A[keep]
    if len(A) >= 3 and corner:
        turns = _turns(A, closed)
        cuts = np.flatnonzero(turns > corner)
        if len(cuts):
            runs = []
            if closed:
                order = np.roll(np.arange(len(A)), -cuts[0])
                R = A[order]
                cut_set = set(((cuts - cuts[0]) % len(A)).tolist()) | {len(A)}
                R = np.vstack([R, R[:1]])
                start = 0
                for c in sorted(cut_set):
                    if c > start:
                        runs.append(R[start:c + 1])
                        start = c
            else:
                start = 0
                for c in list(cuts) + [len(A) - 1]:
                    if c > start:
                        runs.append(A[start:c + 1])
                        start = c
            out = [_spline(r, spacing, False, alpha)[:-1] for r in runs]
            if not closed:
                out.append(A[-1:])
            return np.vstack(out)
    return _spline(A, spacing, closed, alpha)


def _spline(pts, spacing: float, closed: bool = False, alpha: float = 0.5) -> np.ndarray:
    P = [tuple(map(float, p)) for p in pts]
    if len(P) < 2:
        return np.array(P, dtype=float).reshape(-1, 2)
    if closed:
        ext = [P[-1]] + P + [P[0], P[1]]
        segs = len(P)
    else:
        ext = [(2 * P[0][0] - P[1][0], 2 * P[0][1] - P[1][1])] + P + [(2 * P[-1][0] - P[-2][0], 2 * P[-1][1] - P[-2][1])]
        segs = len(P) - 1
    E = np.asarray(ext, dtype=float)
    p0, p1, p2, p3 = E[0:segs], E[1:segs + 1], E[2:segs + 2], E[3:segs + 3]
    l12 = np.hypot(*(p2 - p1).T)
    t1 = np.maximum(np.hypot(*(p1 - p0).T), 1e-6) ** alpha
    t2 = t1 + np.maximum(l12, 1e-6) ** alpha
    t3 = t2 + np.maximum(np.hypot(*(p3 - p2).T), 1e-6) ** alpha
    n = np.maximum(2, np.ceil(l12 / max(spacing, 1e-6))).astype(int)
    i = np.repeat(np.arange(segs), n)                       # which segment each sample is on
    k = np.arange(int(n.sum())) - np.repeat(np.cumsum(n) - n, n)
    T1, T2, T3 = t1[i, None], t2[i, None], t3[i, None]
    t = T1 + (T2 - T1) * (k / n[i])[:, None]
    q0, q1, q2, q3 = p0[i], p1[i], p2[i], p3[i]
    a1 = q0 + (q1 - q0) * (t / T1)
    a2 = q1 + (q2 - q1) * ((t - T1) / (T2 - T1))
    a3 = q2 + (q3 - q2) * ((t - T2) / (T3 - T2))
    b1 = a1 + (a2 - a1) * (t / T2)
    b2 = a2 + (a3 - a2) * ((t - T1) / (T3 - T1))
    out = b1 + (b2 - b1) * ((t - T1) / (T2 - T1))
    return out if closed else np.vstack([out, E[-2:-1]])


def arclen(pts: np.ndarray, closed: bool = False) -> np.ndarray:
    """Cumulative length at each point."""
    pts = np.asarray(pts, dtype=float)
    seg = np.hypot(*np.diff(pts, axis=0).T) if len(pts) > 1 else np.zeros(0)
    return np.concatenate([[0.0], np.cumsum(seg)])


def resample(pts, spacing: float, closed: bool = False) -> np.ndarray:
    pts = np.asarray(pts, dtype=float)
    if closed:
        pts = np.vstack([pts, pts[:1]])
    s = arclen(pts)
    if s[-1] <= 1e-9:
        return pts[:1]
    n = max(2, int(math.ceil(s[-1] / spacing)) + 1)
    u = np.linspace(0, s[-1], n)
    out = np.column_stack([np.interp(u, s, pts[:, 0]), np.interp(u, s, pts[:, 1])])
    return out[:-1] if closed else out


def normals(pts: np.ndarray, closed: bool = False) -> np.ndarray:
    pts = np.asarray(pts, dtype=float)
    if len(pts) < 2:
        return np.zeros_like(pts)
    if closed:
        d = np.concatenate([pts[1:], pts[:1]]) - np.concatenate([pts[-1:], pts[:-1]])
    else:
        d = np.empty_like(pts)
        d[1:-1] = (pts[2:] - pts[:-2]) * 0.5
        d[0], d[-1] = pts[1] - pts[0], pts[-1] - pts[-2]
    ln = np.hypot(d[:, 0], d[:, 1])
    ln[ln < 1e-9] = 1e-9
    return np.column_stack([-d[:, 1] / ln, d[:, 0] / ln])


def signed_area(poly) -> float:
    p = np.asarray(poly, dtype=float)
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def points_in_poly(xs, ys, poly) -> np.ndarray:
    """Even-odd inside test for many points at once."""
    P = np.asarray(poly, dtype=float)
    xs, ys = np.asarray(xs, dtype=float)[:, None], np.asarray(ys, dtype=float)[:, None]
    xi, yi = P[:, 0][None, :], P[:, 1][None, :]
    xj, yj = np.concatenate([P[-1:, 0], P[:-1, 0]])[None, :], np.concatenate([P[-1:, 1], P[:-1, 1]])[None, :]
    dy = np.where(np.abs(yj - yi) < 1e-12, 1e-12, yj - yi)
    cross = ((yi > ys) != (yj > ys)) & (xs < (xj - xi) * (ys - yi) / dy + xi)
    return (np.count_nonzero(cross, axis=1) % 2) == 1


def point_in_poly(x: float, y: float, poly) -> bool:
    return bool(points_in_poly([x], [y], poly)[0])


def bbox(pts):
    p = np.asarray(pts, dtype=float).reshape(-1, 2)
    return float(p[:, 0].min()), float(p[:, 1].min()), float(p[:, 0].max()), float(p[:, 1].max())


def ellipse(cx, cy, rx, ry, n: int = 24, rot: float = 0.0, start: float = 0.0, end: float = 360.0, closed: bool = True):
    """Points on an ellipse (degrees). A partial arc when closed is False."""
    a0, a1 = math.radians(start), math.radians(end)
    count = n if closed else n + 1
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    out = []
    for k in range(count):
        a = a0 + (a1 - a0) * k / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        out.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    return out


def blob(cx, cy, rx, ry, r: random.Random, lumps: float = 0.12, n: int = 10, rot: float = 0.0):
    """A lumpy closed mass: an ellipse whose radius wanders by `lumps` (0.08 to 0.25 reads hand-made)."""
    phase = r.uniform(0, 360)
    out = []
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for k in range(n):
        a = math.radians(phase + 360.0 * k / n)
        m = 1.0 + r.uniform(-lumps, lumps)
        x, y = rx * m * math.cos(a), ry * m * math.sin(a)
        out.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    return out


def mirror_x(pts, axis: float = 0.0):
    return [(2 * axis - x, y) for x, y in pts]


# ---------------------------------------------------------------- affine (a, b, c, d, e, f): x' = ax+by+c, y' = dx+ey+f
IDENTITY = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0)


def compose(m, n):
    """m after n."""
    a, b, c, d, e, f = m
    A, B, C, D, E, F = n
    return (a * A + b * D, a * B + b * E, a * C + b * F + c, d * A + e * D, d * B + e * E, d * C + e * F + f)


def chain(*ms):
    out = IDENTITY
    for m in ms:
        out = compose(out, m)
    return out


def translate(x, y):
    return (1.0, 0.0, float(x), 0.0, 1.0, float(y))


def scale(sx, sy=None):
    sy = sx if sy is None else sy
    return (float(sx), 0.0, 0.0, 0.0, float(sy), 0.0)


def rotate(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return (c, -s, 0.0, s, c, 0.0)


def invert(m):
    a, b, c, d, e, f = m
    det = a * e - b * d
    if abs(det) < 1e-12:
        raise ValueError("singular transform")
    ia, ib, id_, ie = e / det, -b / det, -d / det, a / det
    return (ia, ib, -(ia * c + ib * f), id_, ie, -(id_ * c + ie * f))


def apply(m, pts):
    a, b, c, d, e, f = m
    return [(a * x + b * y + c, d * x + e * y + f) for x, y in pts]


def mscale(m) -> float:
    """Average scale of a transform."""
    return math.sqrt(abs(m[0] * m[4] - m[1] * m[3]))


# ---------------------------------------------------------------- colour
def hex_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_hex(c) -> str:
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(v)))) for v in c)


def mix(a: str, b: str, t: float) -> str:
    ra, rb = hex_rgb(a), hex_rgb(b)
    return rgb_hex([x + (y - x) * t for x, y in zip(ra, rb)])


def hls(c: str):
    r, g, b = (v / 255 for v in hex_rgb(c))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return h * 360, l, s


def _hue_in(h: float, lo: float, hi: float) -> bool:
    return lo <= h <= hi if lo <= hi else (h >= lo or h <= hi)


INK = "#170b08"       # warm sepia-black: every regular line
INK_RED = "#4d140a"   # the finest strokes, slightly see-through
CAPTION = "#ffe21a"   # captions only, never in drawings

ACCENT_HUES = {"gold": (30, 56), "red": (345, 14), "green": (70, 165)}


class Palette:
    """The 4 or 5 locked colours of one video, and the only tones the style derives from them.

    blue: cobalt or periwinkle. skin: hot pink, salmon or orange-red, the whole cast. pale: cream or
    lilac. accents: 1 or 2 of gold, red, green, as {"gold": "#d6a531"}. Ask for a tone by name:
    pal["skin"], pal["skin.shade"], pal["coat"] is an error unless "coat" is an accent name.
    """

    def __init__(self, blue: str, skin: str, pale: str, accents: dict, name: str = "palette"):
        if not 1 <= len(accents) <= 2:
            raise ValueError("Lock 4 or 5 colours: blue, skin, pale and one or two accents.")
        self.name = name
        self.base = {"blue": blue.lower(), "skin": skin.lower(), "pale": pale.lower()}
        self.base.update({k: v.lower() for k, v in accents.items()})
        self.warnings = self._check()
        deep = mix(blue, INK, 0.42)
        t = {}
        for k, c in self.base.items():
            t[k] = c
            t[k + ".shade"] = mix(blue, INK, 0.30) if k == "blue" else mix(c, deep, 0.40)
            t[k + ".light"] = mix(c, pale, 0.40)
        t["skin.shade"] = mix(mix(skin, blue, 0.30), INK, 0.12)
        t["skin.light"] = mix(skin, pale, 0.45)
        h, l, s = hls(pale)
        lilac = _hue_in(h, 240, 320) and s > 0.15
        # eye whites are always pale lilac: the pale itself when it is lilac, else lilac turned from the blue
        hb = hls(blue)[0]
        violet = rgb_hex([v * 255 for v in colorsys.hls_to_rgb(((hb + 38) % 360) / 360, 0.84, 0.40)])
        t["eye"] = pale if lilac else mix(violet, pale, 0.15)
        t["mouth"] = mix(INK_RED, t["skin.shade"], 0.22)
        t["tongue"] = mix(skin, INK_RED, 0.22)
        t["gum"] = mix(t["skin.light"], INK_RED, 0.12)
        t["teeth"] = pale
        t["nail"] = mix(t["skin.shade"], INK, 0.38)
        t["fog"] = mix(pale, blue, 0.45)
        t["ink"] = INK
        t["inkred"] = INK_RED
        gold = next((v for k, v in self.base.items() if k not in ("blue", "skin", "pale")), pale)
        t["night.sky"] = mix(blue, INK, 0.52)
        t["night.lit"] = skin
        t["night.lit2"] = t["skin.light"]
        t["night.shadow"] = blue
        t["night.shadow2"] = t["blue.shade"]
        t["moon"] = pale
        t["day.sky"] = mix(blue, pale, 0.70)
        t["day.lit"] = mix(pale, gold, 0.30)
        t["day.lit2"] = mix(pale, skin, 0.30)
        t["day.shadow"] = mix(blue, skin, 0.24)
        t["day.shadow2"] = mix(t["day.shadow"], INK, 0.22)
        t["interior.room"] = mix(blue, INK, 0.16)
        t["interior.room2"] = mix(blue, INK, 0.38)
        t["interior.shaft"] = mix(t["skin.light"], gold, 0.30)
        self.tones = t
        self._allowed = set(t.values())

    def _check(self):
        w = []
        h, l, s = hls(self.base["blue"])
        if not _hue_in(h, 200, 252):
            w.append(f"blue {self.base['blue']} has hue {h:.0f}; cobalt and periwinkle sit between 200 and 252")
        h, l, s = hls(self.base["skin"])
        if not _hue_in(h, 330, 25) or s < 0.45:
            w.append(f"skin {self.base['skin']} should be hot pink, salmon or orange-red (hue 330 to 25, saturated)")
        h, l, s = hls(self.base["pale"])
        if l < 0.80:
            w.append(f"pale {self.base['pale']} is too dark (lightness {l:.2f}); cream or lilac sits above 0.80")
        for k, v in self.base.items():
            if k in ("blue", "skin", "pale"):
                continue
            hue = hls(v)[0]
            kinds = [n for n, (lo, hi) in ACCENT_HUES.items() if _hue_in(hue, lo, hi)]
            if not kinds:
                w.append(f"accent {k} {v} is not gold, red or green")
        return w

    def __getitem__(self, key: str) -> str:
        if key.startswith("#"):
            if key.lower() not in self._allowed:
                raise KeyError(f"{key} is not in the locked palette. Use a tone name: {', '.join(sorted(self.tones))}")
            return key.lower()
        if key not in self.tones:
            raise KeyError(f"No tone '{key}'. The locked palette has: {', '.join(sorted(self.tones))}")
        return self.tones[key]

    def allowed(self) -> set:
        return set(self._allowed)

    def lighting(self, mode: str):
        """(lit, lit2, shadow, shadow2, sky) for 'night', 'day' or 'interior'."""
        t = self.tones
        if mode == "night":
            return t["night.lit"], t["night.lit2"], t["night.shadow"], t["night.shadow2"], t["night.sky"]
        if mode == "day":
            return t["day.lit"], t["day.lit2"], t["day.shadow"], t["day.shadow2"], t["day.sky"]
        if mode == "interior":
            return t["interior.shaft"], t["skin.light"], t["interior.room"], t["interior.room2"], t["interior.room2"]
        raise ValueError("lighting is 'night', 'day' or 'interior'")
