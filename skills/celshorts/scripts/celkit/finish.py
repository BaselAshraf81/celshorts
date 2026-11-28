"""celkit finish: the old-cartoon pass, run on every composed frame before captions.

1 soften the ink about 1 px          6 gentle bloom
2 unsharp radius 5, 60 percent       7 warm tone
  (each stroke gets a faint pale rim) 8 blacks lifted to deep brown
3 slow, slight mottling of flat fills 9 light vignette
4 colour blurred more than brightness 10 fine grain in brightness only
5 colour shifted 2 px off-register      Fills stay smooth.

All sizes scale with the frame's short side (1080 = 1.0). Works on any RGB frame, so any renderer
(Remotion, Blender, a browser) can export clean frames and run `cel.py finish` on them.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageFilter

DEFAULTS = {
    "soften": 0.9,        # px
    "unsharp_radius": 5.0,
    "unsharp_percent": 60,
    "mottle": 0.022,      # +- fraction of brightness
    "mottle_cell": 54,    # px per noise cell
    "mottle_period": 1.7, # s between noise keys (slow)
    "chroma_blur": 2.2,   # px
    "register": (2, 1),   # px colour shift (x, y)
    "bloom": 0.14,
    "bloom_threshold": 0.70,
    "warm": (1.035, 1.0, 0.93),
    "lift": (0.066, 0.040, 0.028),
    "vignette": 0.16,
    "grain": 0.011,
    "seed": 11,
}


def _noise(seed: int, w: int, h: int) -> np.ndarray:
    return np.random.default_rng(seed).standard_normal((h, w)).astype(np.float32)


class Finisher:
    def __init__(self, size, fps: int = 30, **over):
        self.W, self.H = size
        self.fps = fps
        self.p = dict(DEFAULTS)
        self.p.update(over)
        self.s = min(self.W, self.H) / 1080.0
        yy, xx = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
        nx, ny = (xx / self.W - 0.5) * 2, (yy / self.H - 0.5) * 2
        r = np.sqrt(nx * nx * 0.9 + ny * ny * 0.75)
        t = np.clip((r - 0.55) / 0.6, 0, 1)
        self.vig = (1 - self.p["vignette"] * t * t * (3 - 2 * t))[..., None]
        # warm tone, lifted blacks and vignette folded into one multiply and one add per pixel
        warm = np.array(self.p["warm"], dtype=np.float32)
        lift = np.array(self.p["lift"], dtype=np.float32)
        self.gain = (warm * (1 - lift))[None, None, :] * self.vig / 255.0
        self.offset = lift[None, None, :] * self.vig
        # one big grain plate; each frame reads it from a random offset and sign
        self.pad = 97
        self.plate = np.random.default_rng(self.p["seed"]).standard_normal((self.H + self.pad, self.W + self.pad)).astype(np.float32)
        self.plate *= self.p["grain"]
        self._mot = {}

    def _mottle_field(self, t: float) -> np.ndarray:
        per = self.p["mottle_period"]
        k = int(math.floor(t / per))
        a = t / per - k
        a = a * a * (3 - 2 * a)
        cw = max(2, int(self.W / (self.p["mottle_cell"] * self.s)))
        ch = max(2, int(self.H / (self.p["mottle_cell"] * self.s)))
        fields = []
        for kk in (k, k + 1):
            if kk not in self._mot:
                n = _noise(self.p["seed"] * 1000 + kk, cw, ch)
                img = Image.fromarray(((np.clip(n, -3, 3) / 6 + 0.5) * 255).astype(np.uint8), "L")
                up = np.asarray(img.resize((self.W, self.H), Image.BICUBIC), dtype=np.float32) / 255.0 - 0.5
                self._mot[kk] = up * 2
                if len(self._mot) > 4:
                    self._mot.pop(min(self._mot))
            fields.append(self._mot[kk])
        return fields[0] * (1 - a) + fields[1] * a

    def __call__(self, rgb: np.ndarray, frame: int) -> np.ndarray:
        p, s, W, H = self.p, self.s, self.W, self.H
        img = Image.fromarray(rgb)
        img = img.filter(ImageFilter.GaussianBlur(p["soften"] * s))
        img = img.filter(ImageFilter.UnsharpMask(radius=p["unsharp_radius"] * s, percent=p["unsharp_percent"], threshold=0))
        y, cb, cr = img.convert("YCbCr").split()
        # brightness: slow mottling, on flat fills only (not on the ink)
        Y = np.asarray(y, dtype=np.float32)
        m = self._mottle_field(frame / self.fps)
        Y *= 1 + p["mottle"] * m * np.clip((Y * (1 / 255.0) - 0.22) / 0.3, 0, 1)
        y8 = Image.fromarray(np.clip(Y + 0.5, 0, 255).astype(np.uint8), "L")
        # colour: blurred more than brightness (at half size, it is soft anyway) and printed off register
        dx, dy = (int(round(v * s)) for v in p["register"])
        hw, hh = max(1, W // 2), max(1, H // 2)
        chans = []
        for c in (cb, cr):
            c = c.resize((hw, hh), Image.BILINEAR).filter(ImageFilter.GaussianBlur(p["chroma_blur"] * s / 2)).resize((W, H), Image.BILINEAR)
            if dx or dy:
                shifted = c.copy()
                shifted.paste(c.crop((0, 0, W - max(dx, 0), H - max(dy, 0))), (max(dx, 0), max(dy, 0)))
                c = shifted
            chans.append(c)
        merged = Image.merge("YCbCr", (y8, chans[0], chans[1])).convert("RGB")
        # bloom from the brightest areas, worked out at quarter size
        small = np.asarray(merged.resize((max(1, W // 4), max(1, H // 4)), Image.BILINEAR), dtype=np.float32) * (1 / 255.0)
        lum = small @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
        bright = small * np.clip((lum - p["bloom_threshold"]) / 0.3, 0, 1)[..., None]
        glow = Image.fromarray(np.clip(bright * 255 + 0.5, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6 * s))
        glow = np.asarray(glow.resize((W, H), Image.BILINEAR), dtype=np.float32) * (p["bloom"] / 255.0)
        out = np.asarray(merged, dtype=np.float32)
        out += (255.0 - out) * glow                   # screen
        out *= self.gain                              # warm tone, lifted blacks, vignette
        out += self.offset
        g = np.random.default_rng(p["seed"] * 7919 + frame)
        ox, oy = int(g.integers(0, self.pad)), int(g.integers(0, self.pad))
        grain = self.plate[oy:oy + H, ox:ox + W]
        out += (grain if g.random() < 0.5 else -grain)[..., None]   # grain in brightness only
        out *= 255.0
        out += 0.5
        return np.clip(out, 0, 255).astype(np.uint8)
