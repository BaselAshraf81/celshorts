"""celkit texture: short marks only. Ticks, dots, dash rows, stone, wood, cloth patterns, glints.

Never long hatching. Every helper clips to the shape it textures. Sizes are in output px.
"""
from __future__ import annotations

import math

import numpy as np

from .core import INK, bbox, ellipse, point_in_poly, points_in_poly


def scatter(d, poly, spacing: float, jitter: float = 0.45):
    """Points inside poly on a jittered grid, `spacing` px apart. Deterministic per part."""
    r = d.r()
    P = np.asarray(poly, dtype=float)
    x0, y0, x1, y1 = bbox(P)
    s = d.px(spacing)
    cand = []
    row = 0
    y = y0 + s * 0.5
    while y < y1:
        x = x0 + s * (0.5 + 0.5 * (row % 2))
        while x < x1:
            cand.append((x + r.uniform(-jitter, jitter) * s, y + r.uniform(-jitter, jitter) * s))
            x += s
        y += s * 0.87
        row += 1
    if not cand:
        return []
    C = np.asarray(cand)
    keep = np.zeros(len(C), dtype=bool)
    for i in range(0, len(C), 1024):  # in blocks, so huge walls do not need a huge matrix
        keep[i:i + 1024] = points_in_poly(C[i:i + 1024, 0], C[i:i + 1024, 1], P)
    return [tuple(p) for p in C[keep]]


def ticks(d, poly, spacing: float = 16, angle: float = 70, length: float = 7, w: float = 2.0, cluster=(1, 3),
          spread: float = 4.0, color: str = INK, opacity: float = 1.0, chance: float = 1.0):
    """Short tapered ticks in small clusters: skin, grass, cloth weave, fur tips."""
    r = d.r()
    with d.clipped(poly):
        for x, y in scatter(d, poly, spacing):
            if r.random() > chance:
                continue
            n = r.randint(cluster[0], cluster[1])
            for k in range(n):
                ox = (k - (n - 1) / 2) * d.px(spread)
                d.tick(x + ox, y + r.uniform(-1, 1) * d.px(1.5), angle, length=length, w=w, color=color, opacity=opacity)


def dots(d, poly, spacing: float = 12, rad: float = 1.3, color: str = INK, opacity: float = 1.0, chance: float = 0.8):
    r = d.r()
    for x, y in scatter(d, poly, spacing):
        if r.random() < chance:
            d.dot(x, y, rad=rad * r.uniform(0.7, 1.2), color=color, opacity=opacity)


def pores(d, cx: float, cy: float, rx: float, ry: float, n: int = 9, color: str = INK):
    """A few pores and ticks on a nose or cheek."""
    r = d.r()
    for _ in range(n):
        a, m = r.uniform(0, 6.283), math.sqrt(r.random())
        x, y = cx + math.cos(a) * rx * m, cy + math.sin(a) * ry * m
        if r.random() < 0.65:
            d.dot(x, y, rad=r.uniform(0.9, 1.5), color=color, opacity=0.85)
        else:
            d.tick(x, y, r.uniform(0, 180), length=4, w=1.5, color=color, opacity=0.85)


def stubble(d, poly, spacing: float = 7, angle: float = 95, length: float = 4.0):
    """Bristles: very short ticks pointing roughly down the face."""
    ticks(d, poly, spacing=spacing, angle=angle, length=length, w=1.5, cluster=(1, 1), color=INK, opacity=0.9)


def dash_rows(d, poly, row: float = 9, dash: float = 6, gap: float = 4, angle: float = 0, w: float = 1.9,
              color: str = INK, opacity: float = 1.0, stagger: bool = True):
    """Rows of small dashes for fur, wool and knit. angle is the row direction in degrees."""
    r = d.r()
    P = np.asarray(poly, dtype=float)
    x0, y0, x1, y1 = bbox(P)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    R = math.hypot(x1 - x0, y1 - y0) / 2 + d.px(row)
    a = math.radians(angle)
    ux, uy, vx, vy = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
    with d.clipped(P):
        k = 0
        v = -R
        while v < R:
            u = -R + (d.px(dash + gap) / 2 if stagger and k % 2 else 0) + r.uniform(0, d.px(gap))
            while u < R:
                L = d.px(dash) * r.uniform(0.7, 1.15)
                x, y = cx + ux * u + vx * v, cy + uy * u + vy * v
                if point_in_poly(x, y, P):
                    tilt = math.radians(r.uniform(-14, 14))
                    ex, ey = math.cos(a + tilt) * L / 2, math.sin(a + tilt) * L / 2
                    d.ink([(x - ex, y - ey), (x + ex, y + ey)], w=w, taper=(0.35, 0.45), wobble=0, color=color, opacity=opacity, mod=0.1)
                u += L + d.px(gap) * r.uniform(0.8, 1.3)
            v += d.px(row)
            k += 1


def fur_edge(d, pts, length: float = 8, spacing: float = 6, outward: int = 1, w: float = 2.0, color: str = INK):
    """Tufts along an outline: short ticks leaning out of the shape."""
    from .core import normals, resample
    P = resample(np.asarray(pts, dtype=float), d.px(spacing))
    N = normals(P) * outward
    r = d.r()
    for (x, y), (nx, ny) in zip(P, N):
        L = d.px(length) * r.uniform(0.6, 1.2)
        t = math.atan2(ny, nx) + r.uniform(-0.5, 0.5)
        d.ink([(x - math.cos(t) * L * 0.2, y - math.sin(t) * L * 0.2), (x + math.cos(t) * L, y + math.sin(t) * L)],
              w=w, taper=(0.2, 0.7), wobble=0, color=color, mod=0.1)


def crack(d, x: float, y: float, angle: float, length: float, branches: int = 2, w: float = 2.2, depth: int = 0):
    """A branching crack: jagged, tapered, length in px."""
    r = d.r()
    pts = [(x, y)]
    a = math.radians(angle)
    seg = d.px(length) / 5
    for _ in range(5):
        a += r.uniform(-0.55, 0.55)
        x, y = x + math.cos(a) * seg * r.uniform(0.7, 1.3), y + math.sin(a) * seg * r.uniform(0.7, 1.3)
        pts.append((x, y))
    d.ink(pts, w=w, taper=(0.05, 0.6), wobble=0.2, mod=0.3)
    if depth < 2:
        for _ in range(branches):
            i = r.randint(1, len(pts) - 2)
            bx, by = pts[i]
            crack(d, bx, by, angle + r.choice([-1, 1]) * r.uniform(30, 60), length * r.uniform(0.3, 0.5), 1, w * 0.75, depth + 1)


def masonry(d, poly, course: float = 46, block=(70, 140), gap: float = 0.22, cracks: float = 0.12, w: float = 2.4):
    """Stone: broken course lines, staggered joints, a few branching cracks."""
    r = d.r()
    P = np.asarray(poly, dtype=float)
    x0, y0, x1, y1 = bbox(P)
    with d.clipped(P):
        y = y0 + d.px(course) * r.uniform(0.4, 1.0)
        row = 0
        while y < y1:
            x = x0 - d.px(block[1]) * r.random()
            while x < x1:
                bw = d.px(r.uniform(*block))
                if r.random() > gap:
                    yy = y + r.uniform(-1.5, 1.5) * d.px(1)
                    d.ink([(x + d.px(4), yy), (x + bw * 0.5, yy + d.px(r.uniform(-2, 2))), (x + bw - d.px(4), yy)],
                          w=w, taper=(0.15, 0.25), wobble=0.6)
                jx = x + bw
                if r.random() > gap * 0.6:
                    d.ink([(jx, y - d.px(course) * 0.92), (jx + d.px(r.uniform(-3, 3)), y - d.px(2))], w=w * 0.9, taper=(0.2, 0.3))
                if r.random() < cracks:
                    crack(d, x + bw * r.uniform(0.2, 0.8), y - d.px(course) * r.uniform(0.2, 0.8), r.uniform(20, 160),
                          r.uniform(18, 36), 2, w * 0.8)
                x = jx
            y += d.px(course) * r.uniform(0.85, 1.15)
            row += 1


def planks(d, poly, width: float = 64, angle: float = 90, grain: float = 0.5, knots: float = 0.25, w: float = 2.4):
    """Wood: plank seams with breaks, grain ticks along the plank, a few knots. angle = plank direction."""
    r = d.r()
    P = np.asarray(poly, dtype=float)
    x0, y0, x1, y1 = bbox(P)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    R = math.hypot(x1 - x0, y1 - y0) / 2
    a = math.radians(angle)
    ux, uy, vx, vy = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
    with d.clipped(P):
        v = -R
        while v < R:
            u = -R
            seam = [(cx + ux * u + vx * v, cy + uy * u + vy * v)]
            while u < R:
                u += d.px(r.uniform(60, 140))
                seam.append((cx + ux * u + vx * (v + d.px(r.uniform(-1.5, 1.5))), cy + uy * u + vy * (v + d.px(r.uniform(-1.5, 1.5)))))
            d.ink(seam, w=w, taper=(0.02, 0.02), wobble=0.7)
            for _ in range(int(2 * R / d.px(30) * grain)):
                gu, gv = r.uniform(-R, R), v + d.px(width) * r.uniform(0.2, 0.8)
                gx, gy = cx + ux * gu + vx * gv, cy + uy * gu + vy * gv
                L = d.px(r.uniform(8, 18))
                d.ink([(gx, gy), (gx + ux * L, gy + uy * L)], w=1.8, taper=(0.3, 0.5), wobble=0, opacity=0.9)
            if r.random() < knots:
                ku, kv = r.uniform(-R, R) * 0.8, v + d.px(width) * 0.5
                kx, ky = cx + ux * ku + vx * kv, cy + uy * ku + vy * kv
                d.ink(ellipse(kx, ky, d.px(7), d.px(4), 10, rot=angle), w=2.0, closed=True)
            v += d.px(width)


def plaid(d, poly, color: str, color2: str | None = None, spacing: float = 44, band: float = 9, angle: float = 0):
    """Plaid: crossing hand-cut bands in palette colours with a thin ink thread, clipped to the cloth."""
    P = np.asarray(poly, dtype=float)
    x0, y0, x1, y1 = bbox(P)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    R = math.hypot(x1 - x0, y1 - y0) / 2
    with d.clipped(P):
        for k, (ang, col) in enumerate(((angle, color), (angle + 90, color2 or color))):
            a = math.radians(ang)
            ux, uy, vx, vy = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
            v = -R
            while v < R:
                b = d.px(band)
                quad = [(cx + ux * -R + vx * v, cy + uy * -R + vy * v), (cx + ux * R + vx * v, cy + uy * R + vy * v),
                        (cx + ux * R + vx * (v + b), cy + uy * R + vy * (v + b)), (cx + ux * -R + vx * (v + b), cy + uy * -R + vy * (v + b))]
                d.fill(quad, col, jitter=1.1, grow=0.0, smooth=False)
                mid = v + b / 2
                d.fine([(cx + ux * -R + vx * mid, cy + uy * -R + vy * mid), (cx + ux * R + vx * mid, cy + uy * R + vy * mid)], w=1.3, opacity=0.55,
                       taper=(0.01, 0.01))
                v += d.px(spacing)


def _motif_grid(d, poly, spacing):
    return scatter(d, poly, spacing, jitter=0.08)


def _spiral(cx, cy, r0, r1, turns, a0, sense):
    t = np.linspace(0, 1, max(10, int(turns * 18)))
    a = a0 + sense * turns * 2 * math.pi * t
    rr = r0 + (r1 - r0) * t
    return np.column_stack([cx + rr * np.cos(a), cy + rr * np.sin(a)])


def scrolls(d, poly, color: str, size: float = 46, spacing: float = 104, w: float = 3.2):
    """Brocade: S-scrolls with a curl at each end, gold under a thin ink edge."""
    r = d.r()
    with d.clipped(poly):
        for x, y in _motif_grid(d, poly, spacing):
            s = d.px(size) * r.uniform(0.85, 1.1)
            rot = r.uniform(-20, 20)
            left = _spiral(x - s * 0.34, y, s * 0.04, s * 0.2, 1.25, math.pi / 2, -1)[::-1]
            right = _spiral(x + s * 0.34, y, s * 0.04, s * 0.2, 1.25, -math.pi / 2, -1)
            pts = np.vstack([left, right])
            c, sn = math.cos(math.radians(rot)), math.sin(math.radians(rot))
            pts = np.column_stack([x + (pts[:, 0] - x) * c - (pts[:, 1] - y) * sn, y + (pts[:, 0] - x) * sn + (pts[:, 1] - y) * c])
            d.ink(pts, w=w + 1.8, taper=(0.12, 0.12), wobble=0.2)
            d.ink(pts, w=w, color=color, taper=(0.14, 0.14), wobble=0.2)
            for sgn in (-1, 1):
                lx, ly = x + sgn * s * 0.05, y - s * 0.22
                d.tick(lx, ly, 90 + sgn * 35, length=size * 0.22, w=2.2)


def medallions(d, poly, color: str, size: float = 28, spacing: float = 84):
    """Round medallions with a scalloped rim, an inked inner ring and a centre dot."""
    r = d.r()
    with d.clipped(poly):
        for x, y in _motif_grid(d, poly, spacing):
            s = d.px(size) * r.uniform(0.9, 1.1)
            rim = [(x + s * (1 + 0.1 * math.cos(12 * a)) * math.cos(a), y + s * (1 + 0.1 * math.cos(12 * a)) * math.sin(a))
                   for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
            d.fill(rim, color, jitter=0.4, smooth=False)
            d.ink(rim + rim[:1], w=2.2, taper=(0.02, 0.02), wobble=0.2)
            d.ink(ellipse(x, y, s * 0.55, s * 0.55, 18), w=1.8, closed=True, wobble=0.2)
            d.dot(x, y, rad=2.4)
            for k in range(4):
                a = math.radians(45 + 90 * k)
                d.tick(x + math.cos(a) * s * 0.78, y + math.sin(a) * s * 0.78, math.degrees(a), length=size * 0.18, w=1.8)


def florals(d, poly, color: str, center: str, size: float = 20, spacing: float = 62):
    """Five-petal flowers, inked, scattered with a little rotation."""
    r = d.r()
    with d.clipped(poly):
        for x, y in _motif_grid(d, poly, spacing):
            s = d.px(size) * r.uniform(0.8, 1.1)
            rot = r.uniform(0, 72)
            for k in range(5):
                a = math.radians(rot + k * 72)
                pc = (x + math.cos(a) * s * 0.55, y + math.sin(a) * s * 0.55)
                pet = ellipse(pc[0], pc[1], s * 0.42, s * 0.28, 12, rot=math.degrees(a))
                d.fill(pet, color, jitter=0.3)
                d.ink(pet, w=1.8, closed=True, wobble=0.2)
            d.fill(ellipse(x, y, s * 0.2, s * 0.2, 10), center, jitter=0.2)
            d.dot(x, y, rad=1.6)


def glint(d, x: float, y: float, size: float = 20, color: str = "pale", rot: float = 0):
    """The one sparkle on a lamp, coin or blade: a thin four-point star."""
    pts = []
    for k in range(8):
        a = math.radians(rot + k * 45)
        rr = d.px(size) if k % 2 == 0 else d.px(size) * 0.16
        if k % 4 == 2:
            rr *= 0.7
        pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
    d.add([np.array(pts)], color, 1.0, "fill")
