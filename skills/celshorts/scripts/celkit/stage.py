"""celkit stage: sets built in depth layers, two-tone light, and life in the background.

A Set is drawn in set coordinates (du). depth 1.0 is the plane the cast stands in. Lower depth is
further away and moves less when the camera moves (back 0.6 to 0.85, sky 0.15 to 0.4); higher is
in front and moves more (foreground 1.2 to 1.6). That gives parallax on every camera move.
"""
from __future__ import annotations

import math

import numpy as np

from .core import IDENTITY, bbox, blob, chain, ellipse, rng, rotate, scale, translate


class Layer:
    def __init__(self, name, fn, depth=1.0, z=0, solid=False, focus=False):
        self.name, self.fn, self.depth, self.z, self.solid, self.focus = name, fn, depth, z, solid, focus


class Set:
    """A location. light: 'night', 'day' or 'interior'. sun: angle of the light-split diagonal in degrees
    from vertical (25 to 65 reads as diagonal); use one sun for every surface in the set."""

    def __init__(self, name, palette, light="night", sun=38.0, life=(), bounds=None, home=None, corner=50.0):
        """bounds = (x0, y0, x1, y1) at depth 1: the area the camera may show. Draw every layer so it
        covers that area; the renderer clamps the camera inside it.
        home = (x, y, zoom): the camera you design the set for. Draw every layer and every life
        object as it looks from that camera, in depth-1 units. The kit scales and shifts each depth so
        it lines up exactly at home and slides past the others when the camera moves. Without home,
        each layer is drawn in its own depth's coordinates.
        corner = 50: outlines in this set keep a sharp corner wherever they turn more than 50 degrees (walls,
        gables, windows). Characters and props stay fully smooth. None makes the set smooth too."""
        self.name, self.pal, self.light, self.sun, self.bounds, self.home = name, palette, light, sun, bounds, home
        self.corner = corner
        self.layers: list[Layer] = []
        self.life = list(life)

    def matrix(self, depth: float):
        """Affine from home-view units to this depth's coordinates (identity without home)."""
        if not self.home:
            return IDENTITY
        hx, hy, hz = self.home
        k = hz ** (1.0 - depth)
        return chain(translate(hx * (depth - k), hy * (depth - k)), scale(k))

    def layer(self, name, depth=1.0, z=0, solid=False, focus=False):
        """Decorator: @street.layer('back', depth=0.7, z=-50, solid=True) def back(d): ...
        solid layers cover the whole view and the camera is clamped to stay inside them.
        focus=True keeps the layer sharp in close-ups (only for things right behind the actor)."""
        def deco(fn):
            self.layers.append(Layer(name, fn, depth, z, solid, focus))
            return fn
        return deco

    def tones(self):
        """(lit, lit2, shadow, shadow2, sky) for this set's light."""
        return self.pal.lighting(self.light)


def split_light(d, poly, lit, shadow, sun=38.0, at=0.5, flip=False, jitter=0.9):
    """Two flat tones split by one hard diagonal edge. at: where the edge crosses (0 left .. 1 right).
    The shadow side is right of the edge, or left with flip=True."""
    P = d.fill(poly, lit, jitter=jitter)
    x0, y0, x1, y1 = bbox(P)
    px, py = x0 + (x1 - x0) * at, (y0 + y1) / 2
    a = math.radians(sun)
    dx, dy = math.sin(a), math.cos(a)
    nx, ny = (dy, -dx) if not flip else (-dy, dx)
    R = (x1 - x0 + y1 - y0) * 2
    half = [(px - dx * R, py - dy * R), (px + dx * R, py + dy * R), (px + dx * R + nx * R, py + dy * R + ny * R), (px - dx * R + nx * R, py - dy * R + ny * R)]
    with d.clipped(P):
        d.poly(half, shadow)
    return P


def cast_shadow(d, pts, tone, opacity=1.0):
    """A hard-edged shadow shape (under a ledge, behind a door frame): flat, no blur."""
    d.poly(pts, tone, opacity)


def moon(d, x, y, r, halo=4.0, strength=0.55):
    """A pale moon with a soft halo (the halo is the one soft gradient the style allows)."""
    with d.part("moon"):
        d.fill(ellipse(x, y, r, r, 30), "moon", jitter=0.5)
        d.fill(ellipse(x + r * 0.25, y - r * 0.15, r * 0.24, r * 0.2, 12), "moon.shade" if "moon.shade" in d.pal.tones else "pale.shade", jitter=0.3, opacity=0.35)
        d.ink(ellipse(x, y, r, r, 30, start=200, end=330, closed=False), w=2.6)
    d.glows.append((x, y, r * halo, d.pal["moon"], strength))


# ---------------------------------------------------------------- life: something always moves behind the action
class Life:
    depth, z = 1.0, 0

    def sprites(self, t: float):
        """[(cache key, draw fn, transform into set coordinates, opacity)] for time t."""
        return []


class Smoke(Life):
    """Puffs that rise, swell and fade: chimneys, fires, a gun barrel, steam."""

    def __init__(self, x, y, depth=0.9, z=0, rate=1.1, life=3.4, rise=60, size=30, tone="fog", drift=22, name="smoke"):
        self.x, self.y, self.depth, self.z = x, y, depth, z
        self.rate, self.life, self.rise, self.size, self.tone, self.drift, self.name = rate, life, rise, size, tone, drift, name

    def _puff(self, k):
        def fn(d):
            with d.part(self.name, "puff", k):
                b = blob(0, 0, self.size, self.size * 0.8, d.r(), lumps=0.2, n=9)
                d.fill(b, self.tone, jitter=0.8)
                d.contour(b, w=2.6, strokes=2)
                d.tick(-self.size * 0.3, -self.size * 0.2, 30, length=6, w=1.6)
        return fn

    def sprites(self, t):
        out = []
        k0 = int(math.floor((t - self.life) * self.rate))
        for k in range(k0, int(math.floor(t * self.rate)) + 1):
            age = t - k / self.rate
            if not 0 <= age < self.life:
                continue
            u = age / self.life
            r = rng(self.name, k)
            x = self.x + self.drift * math.sin(k * 1.7 + age * 1.2) + age * 8
            y = self.y - self.rise * age
            s = 0.55 + 1.25 * u
            op = min(1.0, u * 7) * (1 - u) ** 1.3 * 0.92
            out.append(((self.name, "puff", k % 5), self._puff(k % 5), chain(translate(x, y), scale(s), rotate(r.uniform(-30, 30))), op))
        return out


class Fog(Life):
    """Long low bands that drift across: fog, mist, dust, low cloud."""

    def __init__(self, y, x0, x1, depth=1.15, z=400, speed=28, height=70, tone="fog", opacity=0.55, bands=4, name="fog", start=None, fade=1.4):
        """start: when the fog starts rolling in: story seconds or a word ("w:fog"); None = always there."""
        self.y, self.x0, self.x1, self.depth, self.z = y, x0, x1, depth, z
        self.start, self.fade = start, fade
        self.speed, self.height, self.tone, self.opacity, self.bands, self.name = speed, height, tone, opacity, bands, name

    def _band(self, k, length):
        def fn(d):
            with d.part(self.name, k):
                pts = [(-length / 2, 0)]
                r = d.r()
                for i in range(1, 8):
                    pts.append((-length / 2 + length * i / 8, -self.height * r.uniform(0.5, 1.0)))
                pts += [(length / 2, 0)] + [(length / 2 - length * i / 8, self.height * r.uniform(0.15, 0.35)) for i in range(1, 8)]
                d.fill(pts, self.tone, jitter=1.5)
                d.ink(pts[:9], w=2.2, taper=(0.15, 0.15), opacity=0.8)
        return fn

    def sprites(self, t):
        span = self.x1 - self.x0
        length = span / self.bands * 1.35
        out = []
        k_in = 1.0
        if self.start is not None and not isinstance(self.start, str):  # a word start is resolved by the planner
            k_in = min(1.0, max(0.0, (t - self.start) / self.fade))
            if k_in <= 0:
                return out
        for k in range(self.bands):
            x = self.x0 + ((k * span / self.bands + self.speed * t * (1 + 0.15 * (k % 3))) % span)
            y = self.y + (k % 2) * self.height * 0.5
            for wrap in (0, -span):
                roll = (1 - k_in) * span * 0.35
                out.append(((self.name, k), self._band(k, length), translate(x + wrap - roll, y), self.opacity * k_in))
        return out


class Motes(Life):
    """Small specks: embers rising off a fire, dust in a light shaft, snow, rain ticks."""

    def __init__(self, x, y, w, h, depth=1.0, z=50, n=14, rise=40, tone="pale", size=1.8, sway=10, flicker=True, name="motes"):
        self.x, self.y, self.w, self.h, self.depth, self.z = x, y, w, h, depth, z
        self.n, self.rise, self.tone, self.size, self.sway, self.flicker, self.name = n, rise, tone, size, sway, flicker, name

    def _dot(self, d):
        d.dot(0, 0, rad=self.size, color=self.tone)

    def sprites(self, t):
        out = []
        for k in range(self.n):
            r = rng(self.name, k)
            sp = self.rise * r.uniform(0.6, 1.3)
            y = self.y + self.h - ((r.uniform(0, self.h) + sp * t) % self.h)
            x = self.x + r.uniform(0, self.w) + self.sway * math.sin(t * r.uniform(0.8, 1.8) + k)
            op = (0.55 + 0.45 * math.sin(t * r.uniform(6, 11) + k)) if self.flicker else 0.9
            out.append(((self.name, "dot"), self._dot, translate(x, y), max(0.0, op)))
        return out


class Birds(Life):
    """A few birds or bats crossing the sky, wings on a two-drawing flap."""

    def __init__(self, y, x0, x1, depth=0.35, z=-80, n=3, speed=70, size=12, name="birds"):
        self.y, self.x0, self.x1, self.depth, self.z = y, x0, x1, depth, z
        self.n, self.speed, self.size, self.name = n, speed, size, name

    def _bird(self, up):
        def fn(d):
            s = self.size
            wing = -0.55 if up else 0.25
            d.ink([(-s, s * wing), (-s * 0.45, -s * 0.15), (0, s * 0.15)], w=3.0, taper=(0.4, 0.1))
            d.ink([(0, s * 0.15), (s * 0.45, -s * 0.15), (s, s * wing)], w=3.0, taper=(0.1, 0.4))
        return fn

    def sprites(self, t):
        span = self.x1 - self.x0
        out = []
        for k in range(self.n):
            r = rng(self.name, k)
            x = self.x0 + (r.uniform(0, span) + self.speed * t * r.uniform(0.8, 1.2)) % span
            y = self.y + r.uniform(-40, 40) + 6 * math.sin(t * 2 + k)
            up = int((t * 7 + k * 0.5) % 2) == 0
            out.append(((self.name, up), self._bird(up), translate(x, y), 1.0))
        return out


class Twinkle(Life):
    """The sparkle on a lamp, coin or blade, breathing in size."""

    def __init__(self, x, y, depth=1.0, z=60, size=16, period=1.4, name="twinkle"):
        self.x, self.y, self.depth, self.z, self.size, self.period, self.name = x, y, depth, z, size, period, name

    def _star(self, d):
        from .texture import glint
        glint(d, 0, 0, self.size)

    def sprites(self, t):
        u = (t / self.period) % 1.0
        s = 0.55 + 0.6 * abs(math.sin(math.pi * u))
        return [((self.name,), self._star, chain(translate(self.x, self.y), rotate(20 * u), scale(s)), 1.0)]


class Sway(Life):
    """A drawing hanging from a pivot that swings: a rope, a sign, a lantern, a flag, a crowd member's bob."""

    def __init__(self, fn, x, y, depth=1.0, z=0, amp=6.0, hz=0.5, bob=0.0, name="sway"):
        self.fn, self.x, self.y, self.depth, self.z, self.amp, self.hz, self.bob, self.name = fn, x, y, depth, z, amp, hz, bob, name

    def sprites(self, t):
        ph = rng(self.name).uniform(0, 6.28)
        a = self.amp * math.sin(2 * math.pi * self.hz * t + ph)
        dy = self.bob * abs(math.sin(2 * math.pi * self.hz * t + ph))
        return [((self.name,), self.fn, chain(translate(self.x, self.y - dy), rotate(a)), 1.0)]
