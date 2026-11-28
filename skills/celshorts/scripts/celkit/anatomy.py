"""celkit anatomy: the caricature parts. Eyes, brows, noses, ears, mouths, teeth, the jaw drop,
barbed hair, folds and hands. All sizes are in design units unless they end in _px.

Expressions are variant strings: "neutral", "blink", "anger", "smug", "joy", "shock", "fear",
"grief", "talk", with optional modifiers after "+": "smug+look_l", "anger+talk", "neutral+look_up".
"""
from __future__ import annotations

import math

import numpy as np

from .core import INK, apply, catmull_rom, chain, ellipse, normals, resample, rotate, scale, signed_area, translate
from .texture import pores as _pores


def parse_variant(v: str):
    parts = (v or "neutral").split("+")
    return parts[0], set(parts[1:])


def _look(mods):
    x = (-1 if "look_l" in mods else 1 if "look_r" in mods else 0)
    y = (-1 if "look_up" in mods else 1 if "look_down" in mods else 0)
    return x, y


# ---------------------------------------------------------------- eyes and brows
EYE = {  # hood (fraction of eye height covered by the lid), pupil (radius / eye height), tilt of the lid line
    "neutral": (0.42, 0.36, 0.0), "talk": (0.42, 0.36, 0.0), "smug": (0.58, 0.32, -0.05),
    "anger": (0.50, 0.22, 0.30), "grief": (0.52, 0.32, -0.32), "joy": (0.55, 0.34, 0.0),
}


def eye(d, cx, cy, size, variant="neutral", side=1, skin="skin", bags=2, lash_px=5.6):
    """One small hooded eye. side -1 is the screen-left eye, +1 the screen-right eye; size = width."""
    expr, mods = parse_variant(variant)
    lx, ly = _look(mods)
    W, H = size, size * 0.62
    inner, outer = cx - side * W / 2, cx + side * W / 2
    with d.part("eye", side):
        if expr == "blink" or (expr == "joy" and "open" not in mods):
            up = -1 if expr == "joy" else 1
            arc = [(outer, cy), (cx + side * W * 0.25, cy + up * H * 0.32), (cx - side * W * 0.2, cy + up * H * 0.30), (inner, cy + H * 0.05)]
            d.ink(arc, w=lash_px, pressure=[0.9, 1.0, 0.8, 0.4])
            d.ink([(outer + side * d.px(3), cy - H * 0.55), (cx, cy - H * 0.78), (inner, cy - H * 0.52)], w=2.4)
        elif expr in ("shock", "fear"):
            R = W * (0.62 if expr == "shock" else 0.48)
            disc = ellipse(cx, cy - H * 0.15, R, R * 1.06, 22)
            d.fill(disc, "eye", jitter=0.4)
            d.contour(disc, w=3.2, strokes=2)
            pr = 1.7 if expr == "shock" else 2.6
            d.dot(cx + lx * R * 0.35, cy - H * 0.15 + ly * R * 0.3, rad=pr, color=INK)
            if expr == "fear":
                d.ink([(cx - R, cy - H * 0.15 - R * 0.55), (cx, cy - H * 0.15 - R * 1.08), (cx + R, cy - H * 0.15 - R * 0.55)], w=3.0)
        else:
            hood, pr, tilt = EYE.get(expr, EYE["neutral"])
            if "wide" in mods:
                hood *= 0.6
            white = catmull_rom([(outer, cy + H * 0.05), (cx + side * W * 0.22, cy - H * 0.5), (cx - side * W * 0.18, cy - H * 0.52),
                                 (inner, cy), (cx - side * W * 0.15, cy + H * 0.42), (cx + side * W * 0.2, cy + H * 0.42)],
                                d.px(2.0), closed=True)
            d.fill(white, "eye", jitter=0.3, grow=0.6, smooth=False)
            px = cx + lx * W * 0.2 - side * W * 0.04
            py = cy + H * 0.06 + ly * H * 0.16
            with d.clipped(white):
                d.fill(ellipse(px, py, H * pr * 1.05, H * pr, 14), "ink", jitter=0.2)
                lid_y = lambda t: cy - H * 0.52 + H * (hood * 1.05) + tilt * H * (1 - t)  # t=0 inner, 1 outer
                lid = [(inner + (outer - inner) * t, lid_y(t) + math.sin(t * math.pi) * -H * 0.12) for t in np.linspace(0, 1, 7)]
                d.fill([(inner - side * d.px(4), cy - H * 1.2), (outer + side * d.px(4), cy - H * 1.2)] + lid[::-1], skin, jitter=0.2, smooth=False)
            d.ink([(lid[0][0] - side * d.px(2), lid[0][1] + H * 0.08)] + lid + [(outer + side * W * 0.12, lid[-1][1] + H * 0.12)],
                  w=lash_px, pressure=[0.35, 0.9, 1.0, 1.0, 0.8])
            d.ink([(outer + side * d.px(2), cy - H * 0.35), (cx + side * W * 0.1, cy - H * 0.85), (inner - side * d.px(1), cy - H * 0.5)], w=2.3)
            d.fine([(inner, cy + H * 0.08), (cx, cy + H * 0.48), (outer - side * W * 0.1, cy + H * 0.3)], w=1.8)
        for k in range(bags):
            yy = cy + H * (0.82 + 0.38 * k)
            ww = W * (0.78 - 0.12 * k)
            d.fine([(cx - ww / 2, yy - H * 0.1), (cx + side * W * 0.05, yy + H * 0.18), (cx + ww / 2, yy - H * 0.12)], w=2.0, opacity=0.85)


def brow(d, cx, cy, length, variant="neutral", side=1, color="ink", thick=0.24):
    """A bushy brow: solid ink (or pale with an ink rim) with a barbed top edge."""
    expr, mods = parse_variant(variant)
    L = length
    lift, inner_dy, outer_dy, arch = {
        "neutral": (0.0, 0.05, -0.05, 0.12), "talk": (0.0, 0.05, -0.05, 0.12), "blink": (0.0, 0.08, 0.0, 0.10),
        "anger": (0.10, 0.42, -0.16, 0.04), "smug": ((-0.30 if side > 0 else 0.08), 0.06, -0.10, 0.16),
        "joy": (-0.22, 0.0, 0.0, 0.20), "shock": (-0.55, -0.10, 0.02, 0.30), "fear": (-0.42, -0.32, 0.08, 0.10),
        "grief": (-0.15, -0.38, 0.12, 0.02),
    }.get(expr, (0, 0, 0, 0.1))
    inner = (cx - side * L / 2, cy + (lift + inner_dy) * L)
    outer = (cx + side * L / 2, cy + (lift + outer_dy) * L)
    mid = ((inner[0] + outer[0]) / 2, (inner[1] + outer[1]) / 2 - arch * L)
    top = catmull_rom([inner, mid, outer], d.px(3), closed=False)
    N = normals(top)
    if signed_area(np.vstack([top, top[::-1] + 1e-3])) == 0:
        pass
    th = np.linspace(thick * L, thick * L * 0.25, len(top))
    up = -1 if N[len(N) // 2, 1] > 0 else 1
    bottom = top - N * (th * up)[:, None]
    shape = np.vstack([top, bottom[::-1]])
    with d.part("brow", side):
        shape = barbed(d, shape, length_px=6, spacing_px=9, start=0.0, end=0.48)
        if color == "ink":
            d.fill(shape, "ink", jitter=0.3, smooth=False)
        else:
            d.fill(shape, color, jitter=0.3, smooth=False)
            d.ink(np.vstack([shape, shape[:1]]), w=2.6, taper=(0.02, 0.02))


# ---------------------------------------------------------------- nose, ears, folds
def nose(d, x, y, length, width, kind="bulb", skin="skin", light="skin.light", pores_n=8, side=1):
    """A big caricature nose hanging from the bridge point (x, y). kind: bulb, long, hook, snub."""
    L, W = length, width
    tip_y = y + L * (0.82 if kind != "snub" else 0.7)
    with d.part("nose"):
        if kind == "long":
            out = [(x - W * 0.18, y), (x + W * 0.16, y), (x + side * W * 0.42, tip_y - L * 0.1), (x + side * W * 0.5, tip_y + L * 0.12),
                   (x + side * W * 0.1, tip_y + L * 0.2), (x - W * 0.4, tip_y + L * 0.05), (x - W * 0.36, tip_y - L * 0.2)]
        elif kind == "hook":
            out = [(x - W * 0.15, y), (x + W * 0.2, y + L * 0.1), (x + side * W * 0.55, tip_y - L * 0.25), (x + side * W * 0.45, tip_y + L * 0.18),
                   (x + side * W * 0.05, tip_y + L * 0.1), (x - W * 0.42, tip_y), (x - W * 0.3, tip_y - L * 0.35)]
        else:
            r = W * (0.5 if kind == "bulb" else 0.36)
            out = [(x - W * 0.16, y), (x + W * 0.16, y), (x + W * 0.28, tip_y - r * 1.1), (x + r, tip_y - r * 0.2), (x + r * 0.95, tip_y + r * 0.55),
                   (x, tip_y + r * 0.92), (x - r * 0.95, tip_y + r * 0.55), (x - r, tip_y - r * 0.2), (x - W * 0.28, tip_y - r * 1.1)]
        d.fill(out, skin, jitter=0.6)
        hl = [(x - W * 0.1 + side * W * 0.05, tip_y - L * 0.26), (x + side * W * 0.2, tip_y - L * 0.3),
              (x + side * W * 0.26, tip_y - L * 0.12), (x + side * W * 0.04, tip_y - L * 0.06)]
        d.fill(hl, light, jitter=0.4)
        d.ink([out[2], out[3], out[4], out[5], out[6], out[7]] if len(out) > 7 else out[1:], w=4.0)
        d.ink([(x - W * 0.12, y + L * 0.05), (x - W * 0.2, y + L * 0.4)], w=2.6, taper=(0.3, 0.6))
        for s in (-1, 1):
            nx = x + s * W * 0.22
            d.fill(ellipse(nx, tip_y + L * 0.1, W * 0.09, W * 0.06, 10, rot=s * 20), "ink", jitter=0.2)
            d.ink([(x + s * W * 0.48, tip_y - L * 0.02), (x + s * W * 0.56, tip_y + L * 0.12), (x + s * W * 0.36, tip_y + L * 0.2)], w=3.2)
        if pores_n:
            _pores(d, x + side * W * 0.05, tip_y - L * 0.05, W * 0.28, L * 0.15, n=pores_n)


def ear(d, x, y, size, side=1, skin="skin"):
    """A C-shaped ear on the screen side `side`, with an inner curl."""
    s = size
    out = [(x, y - s * 0.5), (x + side * s * 0.45, y - s * 0.6), (x + side * s * 0.62, y - s * 0.1),
           (x + side * s * 0.45, y + s * 0.45), (x + side * s * 0.1, y + s * 0.55)]
    with d.part("ear", side):
        d.fill(out + [(x - side * s * 0.1, y)], skin, jitter=0.5)
        d.ink(out, w=3.8)
        d.ink([(x + side * s * 0.15, y - s * 0.3), (x + side * s * 0.4, y - s * 0.2), (x + side * s * 0.32, y + s * 0.2), (x + side * s * 0.12, y + s * 0.15)], w=2.6)


def fold(d, pts, w=3.0):
    """A deep skin fold: nose to jowl, second chin, neck. Heavy start, long taper."""
    return d.ink(pts, w=w, pressure="flick")


def bags(d, cx, cy, width, n=2):
    """Stacked bags under an eye, cy just below the lower lid."""
    for k in range(n):
        ww = width * (1 - 0.12 * k)
        yy = cy + width * 0.18 * k
        d.fine([(cx - ww / 2, yy), (cx, yy + width * 0.16), (cx + ww / 2, yy - width * 0.02)], w=2.0)


def forehead_lines(d, cx, cy, width, n=3, curve=0.12):
    """Wrinkles that follow the skull: broken arcs across the brow."""
    r = d.r()
    for k in range(n):
        yy = cy - k * width * 0.09
        ww = width * (0.9 - 0.1 * k)
        x0 = cx - ww / 2
        for seg in range(2):
            a = x0 + ww * (0.0 if seg == 0 else 0.55) + r.uniform(0, ww * 0.05)
            b = a + ww * 0.42
            d.ink([(a, yy + curve * width * 0.2), ((a + b) / 2, yy - curve * width * 0.15), (b, yy + curve * width * 0.25)], w=2.2)


def crows_feet(d, x, y, side=1, n=3, length=None):
    L = length or d.px(14)
    for k in range(n):
        a = math.radians((-25 + k * 25) * 1)
        dx, dy = side * math.cos(a) * L, math.sin(a) * L
        d.ink([(x, y), (x + dx, y + dy)], w=2.0, taper=(0.15, 0.6), wobble=0)


# ---------------------------------------------------------------- mouths and the jaw drop
MOUTH = {  # open (fraction of width), smile (-1 down .. 1 up), teeth rows, gums
    "neutral": (0.0, 0.05), "blink": (0.0, 0.05), "smug": (0.0, 0.45), "talk": (0.28, 0.1),
    "joy": (0.40, 0.85), "anger": (0.30, -0.35), "shock": (0.42, -0.15), "fear": (0.30, -0.45), "grief": (0.0, -0.6),
}


def jaw_drop(cx, cy, drop, width, ramp=None):
    """Warp for everything below the mouth line: the jaw really drops and the chin, jowls and beard go with it."""
    ramp = ramp or width * 0.3

    def fn(P):
        P = np.array(P, dtype=float)
        if not len(P):
            return P
        t = np.clip((P[:, 1] - cy) / ramp, 0, 1)
        t = t * t * (3 - 2 * t)
        lat = np.exp(-((P[:, 0] - cx) / width) ** 2 * 1.2)
        P[:, 1] = P[:, 1] + drop * t * (0.3 + 0.7 * lat)
        return P
    return fn


def mouth(d, cx, cy, width, variant="neutral", open=None, smile=None, gold=(), gums=None, skin="skin", side=1, teeth_n=None):
    """A mouth. Closed: a pressure line with corner ticks. Open: lip rim, dark interior, tongue,
    every tooth drawn one by one, gums on a grin. gold: indices of upper teeth drawn in gold.
    Draw it inside d.warped(jaw_drop(...)) to open the jaw with it."""
    expr, mods = parse_variant(variant)
    o, sm = MOUTH.get(expr, MOUTH["neutral"])
    if "talk" in mods:
        o = max(o, 0.26)
    o = o if open is None else open
    sm = sm if smile is None else smile
    W = width
    lc_y = cy - sm * W * 0.22 * (1 if expr != "smug" else (0.4 if side < 0 else 1.0))
    rc_y = cy - sm * W * 0.22 * (1 if expr != "smug" else (1.0 if side < 0 else 0.4))
    L, R = (cx - W / 2, lc_y), (cx + W / 2, rc_y)
    with d.part("mouth"):
        if o < 0.04:
            sag = sm * W * 0.10
            line = [L, (cx - W * 0.25, cy + sag * 0.9), (cx, cy + sag), (cx + W * 0.25, cy + sag * 0.9), R]
            d.ink(line, w=4.4, pressure=[0.5, 1.0, 0.8, 1.0, 0.5])
            for (x, y), s in ((L, -1), (R, 1)):
                d.ink([(x - s * W * 0.02, y + W * 0.02), (x + s * W * 0.06, y - W * 0.03 - max(sm, 0) * W * 0.04)], w=2.6, taper=(0.2, 0.6))
            d.fine([(cx - W * 0.16, cy + W * 0.2 + sag), (cx, cy + W * 0.25 + sag), (cx + W * 0.16, cy + W * 0.2 + sag)], w=2.0)
            return
        top_h = W * (0.06 + 0.1 * max(0, -sm)) if expr != "joy" else W * 0.02
        bot_h = W * o * (1.2 if expr in ("shock", "fear") else 1.0) + W * 0.08
        upper = [L, (cx - W * 0.28, cy - top_h), (cx, cy - top_h * 1.15), (cx + W * 0.28, cy - top_h), R]
        if expr == "joy" or sm > 0.4:
            upper = [L, (cx - W * 0.3, cy - top_h * 0.2 + sm * W * 0.02), (cx, cy + sm * W * 0.04), (cx + W * 0.3, cy - top_h * 0.2 + sm * W * 0.02), R]
        lower = [R, (cx + W * 0.3, cy + bot_h * 0.8), (cx, cy + bot_h), (cx - W * 0.3, cy + bot_h * 0.8)]
        open_pts = catmull_rom(upper + lower, d.px(2.0), closed=True)
        rim = open_pts + normals(open_pts, closed=True) * (-1 if signed_area(open_pts) > 0 else 1) * W * 0.07
        d.fill(rim, skin + ".shade" if "." not in skin else skin, jitter=0.4, smooth=False)
        d.fill(open_pts, "mouth", jitter=0.25, grow=0.0, smooth=False)
        with d.clipped(open_pts):
            y_top = lambda x: np.interp(x, [p[0] for p in upper], [p[1] for p in upper])
            y_bot = lambda x: np.interp(x, [p[0] for p in lower[::-1]] + [R[0]], [p[1] for p in lower[::-1]] + [R[1]])
            if expr in ("shock", "fear", "talk", "grief") or "talk" in mods:
                d.fill(ellipse(cx, cy + bot_h * 0.92, W * 0.3, bot_h * 0.36, 16), "tongue", jitter=0.4)
                d.fine([(cx, cy + bot_h * 0.66), (cx + W * 0.01, cy + bot_h * 0.9)], w=2.0)
            n = teeth_n or max(6, int(round(W / d.px(20))))
            tw = W / n
            show_gums = gums if gums is not None else (expr == "joy" or sm > 0.6)
            gum_h = W * 0.05 if show_gums else 0.0
            for row in ("lower", "upper"):
                for i in range(n):
                    x0 = cx - W / 2 + i * tw + tw * 0.06
                    x1 = x0 + tw * 0.88
                    xm = (x0 + x1) / 2
                    canine = i in (1, n - 2)
                    if row == "upper":
                        base = float(y_top(xm)) + gum_h
                        hgt = W * (0.15 + (0.03 if canine else 0.0)) * (0.8 if expr == "anger" else 1.0)
                        tooth = [(x0, base - W * 0.04), (x1, base - W * 0.04), (x1, base + hgt * 0.78), (x1 - tw * 0.16, base + hgt),
                                 (x0 + tw * 0.16, base + hgt), (x0, base + hgt * 0.78)]
                        col = "gold" if i in gold and "gold" in d.pal.tones else "teeth"
                    else:
                        base = float(y_bot(xm))
                        hgt = W * (0.11 if expr != "anger" else 0.15)
                        tooth = [(x0, base + W * 0.04), (x1, base + W * 0.04), (x1, base - hgt * 0.78), (x1 - tw * 0.16, base - hgt),
                                 (x0 + tw * 0.16, base - hgt), (x0, base - hgt * 0.78)]
                        col = "teeth"
                    d.fill(tooth, col, jitter=0.25, grow=0.2)
                    d.ink(tooth + [tooth[0]], w=1.9, taper=(0.05, 0.05), wobble=0.15, opacity=0.95)
                    if col == "gold" and row == "upper":
                        d.dot(xm - tw * 0.12, base + hgt * 0.35, rad=1.8, color="pale")
            if show_gums:
                band = [(cx - W / 2, float(y_top(cx - W / 2)))] + [(x, float(y_top(x)) + gum_h * 1.1) for x in np.linspace(cx - W / 2, cx + W / 2, 9)] + \
                       [(cx + W / 2, float(y_top(cx + W / 2)))] + [(x, float(y_top(x)) - W * 0.06) for x in np.linspace(cx + W / 2, cx - W / 2, 9)]
                d.fill(band, "gum", jitter=0.2, smooth=False)
        d.contour(rim, w=4.0, strokes=2)
        d.fine(np.vstack([open_pts, open_pts[:1]]), w=2.0, taper=(0.05, 0.05))


# ---------------------------------------------------------------- hair with barbed edges
def barbed(d, pts, length_px=7, spacing_px=11, start=0.0, end=1.0, outward=1):
    """The closed outline with small barbs along the fraction [start, end] of its length."""
    P = resample(np.asarray(pts, dtype=float), d.px(spacing_px) / 2, closed=True)
    if len(P) < 6:
        return P
    N = normals(P, closed=True) * (-1 if signed_area(P) > 0 else 1) * outward
    r = d.r()
    n = len(P)
    out = []
    for i in range(n):
        u = i / n
        q = P[i]
        if start <= u <= end and i % 2 == 0:
            q = q + N[i] * d.px(length_px) * r.uniform(0.6, 1.25)
        out.append(q)
    return np.array(out)


def hair_mass(d, pts, color="ink", barb_px=7, spacing_px=11, edge=(0.0, 1.0), rim_px=3.0, outward=1):
    """Solid black (color='ink') or pale facial hair and hair masses, with barbed edges."""
    with d.part("hair", int(pts[0][0]), int(pts[0][1])):
        shape = barbed(d, pts, barb_px, spacing_px, edge[0], edge[1], outward)
        d.fill(shape, color, jitter=0.3, smooth=False)
        if color != "ink":
            d.ink(np.vstack([shape, shape[:1]]), w=rim_px, taper=(0.02, 0.02))
    return shape


def moustache(d, cx, cy, width, droop=0.45, thick=0.32, color="ink", barb_px=7):
    """Two lobes from under the nose, sweeping out and down, barbed on the lower edge."""
    W = width
    for s in (-1, 1):
        top = [(cx, cy), (cx + s * W * 0.25, cy - W * 0.04), (cx + s * W * 0.45, cy + droop * W * 0.25), (cx + s * W * 0.55, cy + droop * W * 0.55)]
        bot = [(cx + s * W * 0.47, cy + droop * W * 0.5 + W * 0.05), (cx + s * W * 0.32, cy + thick * W * 0.75), (cx + s * W * 0.08, cy + thick * W * 0.8)]
        lobe = top + bot
        with d.part("moustache", s):
            hair_mass(d, lobe if s > 0 else lobe[::-1], color=color, barb_px=barb_px, spacing_px=10, edge=(0.45, 0.98) if s > 0 else (0.02, 0.55))


# ---------------------------------------------------------------- hands
POSES = {  # curl per joint (degrees) for index, middle, ring, pinky; thumb (angle from up, curl)
    "open": ([4, 6, 4], [5, 7, 5], [6, 8, 5], [8, 9, 6], (-50, 8)),
    "relaxed": ([18, 26, 18], [22, 30, 20], [25, 32, 22], [28, 34, 22], (-44, 18)),
    "point": ([0, 3, 2], [92, 100, 60], [95, 100, 60], [95, 100, 60], (-28, 40)),
    "fist": ([92, 100, 70], [94, 102, 70], [96, 102, 70], [98, 104, 70], (-12, 60)),
    "hold": ([55, 65, 40], [60, 70, 40], [64, 72, 40], [68, 74, 40], (-28, 45)),
    "pinch": ([28, 62, 42], [40, 55, 35], [50, 60, 35], [60, 66, 35], (-18, 30)),
}


def hand(d, x, y, angle=0.0, size=60.0, pose="open", lit=True, view="back", ring=None, mirror=False, spread=1.0):
    """A caricature hand. Wrist at (x, y); fingers point along `angle` (0 = up, degrees clockwise).
    size = palm length. view 'back' shows knuckle bumps and nails, 'palm' shows creases and pads.
    lit=False draws the hand in shade (the second hand). ring = (finger 0..3, tone) or None.
    Returns anchors: palm, pinch, grip (where a held prop goes) and tips, in drawing units."""
    base = "skin" if lit else "skin.shade"
    hi = "skin.light" if lit else "skin"
    M = chain(translate(x, y), rotate(angle), scale(-1 if mirror else 1, 1))
    S = size
    curls = POSES.get(pose, POSES["open"])
    toward = -1 if view == "palm" else 1  # curling sends fingertips away (+z) on a back view
    roots = [(-0.30 * S, -0.98 * S), (-0.09 * S, -1.04 * S), (0.12 * S, -1.02 * S), (0.31 * S, -0.94 * S)]
    lens = [0.78, 0.88, 0.82, 0.62]
    wids = [0.23, 0.245, 0.225, 0.19]
    fans = [-9, -2, 5, 12]
    fingers = []
    for f in range(4):
        jx, jy, z = roots[f][0], roots[f][1], 0.0
        dirang = math.radians(fans[f] * spread)
        tot = 0.0
        pts, zs = [(jx, jy)], [0.0]
        for seg, frac in enumerate((0.44, 0.31, 0.25)):
            tot += curls[f][seg]
            L = lens[f] * S * frac
            c = math.radians(tot)
            jx += math.sin(dirang) * L * math.cos(c)
            jy += -math.cos(dirang) * L * math.cos(c)
            z += toward * L * math.sin(c)
            pts.append((jx, jy))
            zs.append(z)
        fingers.append((f, pts, zs, wids[f] * S, tot))
    tspread, tcurl = curls[4]
    th_root = (-0.34 * S, -0.30 * S)
    ta = math.radians(tspread)
    thumb = [th_root]
    tz = [0.0]
    jx, jy, z, tot = th_root[0], th_root[1], 0.0, 0.0
    for frac in (0.55, 0.45):
        tot += tcurl
        L = 0.56 * S * frac
        c = math.radians(tot)
        jx += math.sin(ta) * L * math.cos(c) - 0.0
        jy += -math.cos(ta) * L * math.cos(c)
        z += -1 * L * math.sin(c) * (1 if view == "palm" else -1)
        thumb.append((jx, jy))
        tz.append(z)

    def W(p):
        return apply(M, [p])[0]

    palm_mid = W((0.0, -0.5 * S))

    def draw_finger(tag, pts, zs, w, total_curl, nail_side, has_ring):
        P = [W(p) for p in pts]
        widths = [w * 1.0, w * 1.05, w * 0.98, w * 0.86]
        polys = []
        for i in range(len(P) - 1):
            (ax, ay), (bx, by) = P[i], P[i + 1]
            dx, dy = bx - ax, by - ay
            L = math.hypot(dx, dy) or 1e-6
            nx, ny = -dy / L, dx / L
            wa, wb = widths[i] / 2, widths[i + 1] / 2
            polys.append([(ax + nx * wa, ay + ny * wa), (bx + nx * wb, by + ny * wb), (bx - nx * wb, by - ny * wb), (ax - nx * wa, ay - ny * wa)])
        for i, (px, py) in enumerate(P):
            polys.append(ellipse(px, py, widths[i] / 2, widths[i] / 2, 14))
        polys = [np.array(p) if signed_area(p) > 0 else np.array(p)[::-1] for p in polys]
        d.add(polys, base, 1.0, "fill")
        for i in range(len(P) - 1):
            (ax, ay), (bx, by) = P[i], P[i + 1]
            dx, dy = bx - ax, by - ay
            L = math.hypot(dx, dy)
            if L < d.px(3):
                continue
            nx, ny = -dy / L, dx / L
            for s in (1, -1):
                wa, wb = widths[i] / 2 * s, widths[i + 1] / 2 * s
                d.ink([(ax + nx * wa * 1.02, ay + ny * wa * 1.02), ((ax + bx) / 2 + nx * (wa + wb) * 0.46, (ay + by) / 2 + ny * (wa + wb) * 0.46),
                       (bx + nx * wb, by + ny * wb)], w=3.0, taper=(0.12, 0.15))
        tx, ty = P[-1]
        px_, py_ = P[-2]
        a = math.degrees(math.atan2(ty - py_, tx - px_)) if math.hypot(tx - px_, ty - py_) > d.px(2) else -90 + angle
        foreshort = math.hypot(tx - px_, ty - py_) < widths[-1] * 0.5
        if total_curl > 100 and not foreshort:
            # a curled finger folds its tip back under the knuckles: the outermost joint is the bump you see,
            # so ink that joint on the side facing away from the middle of the palm, wrapped a little round
            hx, hy = palm_mid
            k = max(range(1, len(P)), key=lambda i: math.hypot(P[i][0] - hx, P[i][1] - hy))
            kx, ky = P[k]
            a = math.degrees(math.atan2(ky - hy, kx - hx))
            arc = ellipse(kx, ky, widths[k] / 2, widths[k] / 2, 14, rot=a - 90, start=-25, end=205, closed=False)
        else:
            arc = ellipse(tx, ty, widths[-1] / 2, widths[-1] / 2, 12, rot=a - 90, start=0, end=360 if foreshort else 180, closed=False)
        d.ink(arc, w=3.2, taper=(0.1, 0.1))
        for j in (1, 2):
            if j >= len(P) - 1:
                continue
            (jx, jy) = P[j]
            (qx, qy) = P[j + 1]
            L = math.hypot(qx - jx, qy - jy) or 1e-6
            nx, ny = -(qy - jy) / L, (qx - jx) / L
            for s in (-0.22, 0.22):
                cxp, cyp = jx + nx * widths[j] * s, jy + ny * widths[j] * s
                d.ink([(cxp - nx * widths[j] * 0.12, cyp - ny * widths[j] * 0.12), (cxp + nx * widths[j] * 0.12 + (qx - jx) / L * d.px(1.5),
                       cyp + ny * widths[j] * 0.12 + (qy - jy) / L * d.px(1.5))], w=1.8, taper=(0.3, 0.3), wobble=0)
        if nail_side:
            (ax, ay), (bx, by) = P[-2], P[-1]
            dx, dy = bx - ax, by - ay
            L = math.hypot(dx, dy)
            if L > widths[-1] * 0.6:
                ux, uy = dx / L, dy / L
                nx, ny = -uy, ux
                s0, s1, hw = 0.38, 0.86, widths[-1] * 0.28
                nail = [(ax + ux * L * s0 + nx * hw, ay + uy * L * s0 + ny * hw), (ax + ux * L * s1 + nx * hw * 0.9, ay + uy * L * s1 + ny * hw * 0.9),
                        (ax + ux * L * (s1 + 0.06), ay + uy * L * (s1 + 0.06)), (ax + ux * L * s1 - nx * hw * 0.9, ay + uy * L * s1 - ny * hw * 0.9),
                        (ax + ux * L * s0 - nx * hw, ay + uy * L * s0 - ny * hw)]
                d.fill(nail, "nail", jitter=0.15, grow=0.0)
                d.fine(nail + [nail[0]], w=1.6, taper=(0.05, 0.05))
        if has_ring:
            (ax, ay), (bx, by) = P[0], P[1]
            mx, my = ax + (bx - ax) * 0.55, ay + (by - ay) * 0.55
            dx, dy = bx - ax, by - ay
            L = math.hypot(dx, dy) or 1e-6
            nx, ny = -dy / L, dx / L
            hw = widths[0] * 0.58
            ux, uy = dx / L * widths[0] * 0.16, dy / L * widths[0] * 0.16
            band = [(mx + nx * hw - ux, my + ny * hw - uy), (mx + nx * hw + ux, my + ny * hw + uy), (mx - nx * hw + ux, my - ny * hw + uy), (mx - nx * hw - ux, my - ny * hw - uy)]
            d.fill(band, ring[1], jitter=0.2)
            d.ink(band + [band[0]], w=2.2, taper=(0.05, 0.05))
            d.dot(mx + nx * hw * 0.4, my + ny * hw * 0.4, rad=1.6, color="pale")

    palm = [(-0.34 * S, 0.02 * S), (0.30 * S, 0.02 * S), (0.42 * S, -0.55 * S), (0.42 * S, -0.92 * S), (0.1 * S, -1.08 * S),
            (-0.30 * S, -1.06 * S), (-0.44 * S, -0.8 * S), (-0.5 * S, -0.42 * S)]
    behind = [f for f in fingers if sum(f[2]) / len(f[2]) > S * 0.05]
    front = [f for f in fingers if f not in behind]
    with d.part("hand", pose, view, lit):
        for f, pts, zs, w, tot in behind:
            with d.part("finger", f):
                draw_finger(f, pts, zs, w, tot, view == "back" and tot < 100, ring is not None and ring[0] == f)
        thumb_front = view == "palm" or tcurl > 30
        if not thumb_front:
            with d.part("thumb"):
                draw_finger("t", thumb, tz, 0.26 * S, tcurl * 2, view == "back", False)
        Pp = [W(p) for p in palm]
        d.fill(Pp, base, jitter=0.6)
        d.fill([W((-0.05 * S, -0.75 * S)), W((0.3 * S, -0.82 * S)), W((0.32 * S, -0.55 * S)), W((0.02 * S, -0.5 * S))], hi, jitter=0.5)
        d.ink([Pp[1], Pp[2], Pp[3]], w=3.6)
        d.ink([Pp[-1], Pp[0], (Pp[0][0] + (Pp[1][0] - Pp[0][0]) * 0.3, Pp[0][1] + (Pp[1][1] - Pp[0][1]) * 0.3)], w=3.4, taper=(0.1, 0.6))
        d.ink([Pp[5], Pp[6], Pp[7]], w=3.4)
        if view == "back":
            for f in range(4):
                rx, ry = roots[f]
                d.ink([W((rx - wids[f] * S * 0.35, ry + 0.06 * S)), W((rx, ry - 0.02 * S)), W((rx + wids[f] * S * 0.35, ry + 0.06 * S))], w=2.2, taper=(0.3, 0.3))
                d.ink([W((rx - 0.03 * S, ry + 0.16 * S)), W((rx + 0.02 * S, ry + 0.38 * S))], w=1.7, taper=(0.3, 0.6), opacity=0.8)
        else:
            d.ink([W((-0.36 * S, -0.62 * S)), W((-0.05 * S, -0.52 * S)), W((0.3 * S, -0.6 * S))], w=2.0)
            d.ink([W((-0.32 * S, -0.3 * S)), W((-0.12 * S, -0.42 * S)), W((0.05 * S, -0.2 * S))], w=1.8)
        for f, pts, zs, w, tot in front:
            with d.part("finger", f):
                draw_finger(f, pts, zs, w, tot, (view == "back" and tot < 100) or (view == "palm" and tot > 150), ring is not None and ring[0] == f)
        if thumb_front:
            with d.part("thumb"):
                draw_finger("t", thumb, tz, 0.27 * S, tcurl * 2, view == "back" or tcurl > 40, False)
    tip = lambda f: W(fingers[f][1][-1])
    pinch = ((W(thumb[-1])[0] + tip(0)[0]) / 2, (W(thumb[-1])[1] + tip(0)[1]) / 2)
    return {"palm": W((0, -0.5 * S)), "pinch": pinch, "grip": W((0.0, -0.95 * S)), "tips": [tip(f) for f in range(4)], "thumb": W(thumb[-1])}
