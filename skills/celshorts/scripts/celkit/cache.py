"""celkit cache: every drawing is rasterised once per zoom bucket and reused on every frame.

Buckets are steps of 2^(1/3). A part seen at 1.7 px per du is drawn at the 1.587 bucket, so its
lines stay within about 12 percent of their designed width at any zoom, and a close-up gets a
fresh drawing with thin lines instead of a blown-up wide shot.
"""
from __future__ import annotations

import hashlib
import json
import math
import os

import numpy as np
from PIL import Image, ImageFilter

from .ink import Drawing
from .raster import rasterize


def bucket(s: float) -> float:
    s = max(s, 1e-3)
    return 2.0 ** (round(3 * math.log2(s)) / 3.0)


class Raster:
    """A cached RGBA drawing (premultiplied 'RGBa' for clean resampling) and where it sits in du."""
    __slots__ = ("img", "x0", "y0", "scale", "anchors")

    def __init__(self, img, x0, y0, scale, anchors):
        self.img, self.x0, self.y0, self.scale, self.anchors = img, x0, y0, scale, anchors


class Cache:
    def __init__(self, root: str | None = None, key: str = "", limit_mb: int = 1500):
        self.mem: dict = {}
        self.root = root
        self.key = key
        self.bytes, self.limit = 0, limit_mb * 1024 * 1024
        if root:
            os.makedirs(root, exist_ok=True)

    def _path(self, k):
        h = hashlib.blake2b(repr((self.key,) + k).encode(), digest_size=10).hexdigest()
        return os.path.join(self.root, h)

    def get(self, k, draw_fn, pal, scale: float, blur: float = 0.0, name: str = "", view=None) -> Raster:
        """k identifies the drawing; draw_fn(d) draws it. Returns the raster at `scale` px per du.
        view = (x0, y0, x1, y1) in du: only that part is drawn (set layers in one shot)."""
        full = k + (round(scale, 4), round(blur, 2)) + ((tuple(round(v) for v in view),) if view else ())
        hit = self.mem.get(full)
        if hit is not None:
            return hit
        path = self._path(full) if self.root else None
        if path and os.path.exists(path + ".png") and os.path.exists(path + ".json"):
            try:
                with open(path + ".json") as fh:
                    meta = json.load(fh)
                with Image.open(path + ".png") as im:
                    img = im.convert("RGBA").convert("RGBa")
                r = Raster(img, meta["x0"], meta["y0"], scale, {a: tuple(v) for a, v in meta["anchors"].items()})
                self._keep(full, r)
                return r
            except (OSError, ValueError, KeyError):
                pass  # half-written by a parallel job: draw it again
        if blur > 0:
            base = self.get(k, draw_fn, pal, scale, 0.0, name, view)
            img = base.img.convert("RGBA")
            pad = int(blur * 3)
            canvas = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
            canvas.paste(img, (pad, pad))
            img = canvas.convert("RGBa").filter(ImageFilter.GaussianBlur(blur))
            r = Raster(img, base.x0 - pad / scale, base.y0 - pad / scale, scale, base.anchors)
        else:
            d = Drawing(pal, ppu=scale, name=name or "/".join(map(str, k)))
            d.anchors = {}
            d.glows = []
            d.view = view
            draw_fn(d)
            img, (x0, y0) = rasterize(d, scale=scale)
            if d.glows:
                img = _apply_glows(img, x0, y0, scale, d.glows)
            r = Raster(img.convert("RGBa"), x0, y0, scale, dict(d.anchors))
        if path:
            _write(path, r)
        self._keep(full, r)
        return r

    def _keep(self, full, r):
        self.mem[full] = r
        self.bytes += r.img.width * r.img.height * 4
        if self.bytes > self.limit:   # forget the oldest rasters; they reload from disk if needed again
            for key in list(self.mem)[: max(1, len(self.mem) // 3)]:
                old = self.mem.pop(key, None)
                if old is not None:
                    self.bytes -= old.img.width * old.img.height * 4


def _dump(f, obj):
    with open(f, "w") as fh:
        json.dump(obj, fh)


def _write(path, r):
    """Save atomically; if a parallel job got there first, keep theirs (it is the same drawing)."""
    for ext, save in ((".png", lambda f: r.img.convert("RGBA").save(f, format="PNG", compress_level=1)),
                      (".json", lambda f: _dump(f, {"x0": r.x0, "y0": r.y0, "anchors": r.anchors}))):
        tmp = f"{path}.{os.getpid()}.tmp{ext}"
        try:
            save(tmp)
            os.replace(tmp, path + ext)
        except OSError:
            try:
                os.remove(tmp)
            except OSError:
                pass


def _apply_glows(img, x0, y0, scale, glows):
    """Soft halos (moon, lamps): the only soft gradient in the style, and never on a character."""
    from .core import hex_rgb
    a = np.asarray(img, dtype=np.float32) / 255.0
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    for (gx, gy, rad, color, strength) in glows:
        cx, cy, rr = (gx - x0) * scale, (gy - y0) * scale, max(rad * scale, 1.0)
        g = strength * np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (rr * rr)))
        col = np.array(hex_rgb(color), dtype=np.float32) / 255.0
        rgb = a[..., :3]
        a[..., :3] = 1 - (1 - rgb) * (1 - col * g[..., None])  # screen, so it only brightens
    return Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8), "RGBA")
