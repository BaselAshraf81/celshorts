"""celkit raster: Drawing -> SVG -> RGBA image.

Backends, in order of preference when backend='auto':
  rsvg-convert (the source pipeline), resvg, cairosvg, then 'builtin', which rasterises the same
  polygons with Pillow at 4x supersampling. The builtin needs nothing but Pillow and numpy, so the
  kit runs on any machine. Set CELKIT_RASTER=rsvg|resvg|cairosvg|builtin to force one.
"""
from __future__ import annotations

import io
import math
import os
import shutil
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw

from .core import hex_rgb
from .ink import shape_box

_BACKEND = [None]


def available_backends():
    out = []
    if shutil.which("rsvg-convert"):
        out.append("rsvg")
    if shutil.which("resvg"):
        out.append("resvg")
    try:
        import cairosvg  # noqa: F401
        out.append("cairosvg")
    except Exception:
        pass
    out.append("builtin")
    return out


def backend() -> str:
    if _BACKEND[0] is None:
        forced = os.environ.get("CELKIT_RASTER", "").strip().lower()
        avail = available_backends()
        _BACKEND[0] = forced if forced in avail else avail[0]
    return _BACKEND[0]


def frame_rect(drawing, pad_px: float = 6.0, scale: float = 1.0):
    """Pixel-aligned rectangle (x0, y0, w, h) in du that holds the drawing at `scale` px per du."""
    x0, y0, x1, y1 = drawing.bounds()
    pad = pad_px / scale
    x0 = math.floor((x0 - pad) * scale) / scale
    y0 = math.floor((y0 - pad) * scale) / scale
    w = int(math.ceil((x1 + pad - x0) * scale))
    h = int(math.ceil((y1 + pad - y0) * scale))
    return x0, y0, max(1, w), max(1, h)


def _d(p) -> str:
    return "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in p) + "Z"


def to_svg(drawing, scale: float = 1.0, rect=None) -> str:
    """The drawing as SVG: filled paths only, fill-rule nonzero, every subpath counter-clockwise.
    Clipped shapes sit in nested <g clip-path> groups."""
    x0, y0, w, h = rect or frame_rect(drawing, scale=scale)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
           f'viewBox="{x0:.3f} {y0:.3f} {w / scale:.3f} {h / scale:.3f}">']
    clips: dict[int, str] = {}
    body = []
    for s in drawing.shapes:
        op = "" if s.opacity >= 0.999 else f' fill-opacity="{s.opacity:.3f}"'
        el = f'<path d="{"".join(_d(p) for p in s.polys)}" fill="{s.color}"{op}/>'
        for c in reversed(s.clip or []):
            cid = clips.setdefault(id(c), f"c{len(clips)}")
            if not any(cid in x for x in out[1:]):
                out.append(f'<clipPath id="{cid}"><path d="{_d(c)}"/></clipPath>')
            el = f'<g clip-path="url(#{cid})">{el}</g>'
        body.append(el)
    out += body
    out.append("</svg>")
    return "\n".join(out)


def _mask(polys, x0, y0, scale, bx0, by0, mw, mh, ss) -> Image.Image:
    mask = Image.new("L", (mw, mh), 0)
    dr = ImageDraw.Draw(mask)
    off = np.array([x0 + bx0 / scale, y0 + by0 / scale])
    for p in polys:
        dr.polygon(((p - off) * (scale * ss)).ravel().tolist(), fill=255)
    return mask


def _builtin(drawing, scale: float, rect, ss: int = 4) -> Image.Image:
    """Each shape: a supersampled coverage mask, cut by its clips, pasted as flat colour onto a
    premultiplied canvas (so 'over' is a plain linear blend, done in C by Pillow)."""
    from PIL import ImageChops
    x0, y0, W, H = rect
    canvas = Image.new("RGBa", (W, H), (0, 0, 0, 0))
    for s in drawing.shapes:
        if not s.polys:
            continue
        box = shape_box(s)
        if not box:
            continue
        bx0, by0 = max(0, int(math.floor((box[0] - x0) * scale)) - 1), max(0, int(math.floor((box[1] - y0) * scale)) - 1)
        bx1, by1 = min(W, int(math.ceil((box[2] - x0) * scale)) + 1), min(H, int(math.ceil((box[3] - y0) * scale)) + 1)
        if bx1 <= bx0 or by1 <= by0:
            continue
        area = (bx1 - bx0) * (by1 - by0)
        k = ss if area * ss * ss <= 6e6 else 2 if area <= 4e6 else 1  # big flat masses need less antialiasing
        mw, mh = (bx1 - bx0) * k, (by1 - by0) * k
        mask = _mask(s.polys, x0, y0, scale, bx0, by0, mw, mh, k)
        for c in s.clip or []:
            mask = ImageChops.multiply(mask, _mask([c], x0, y0, scale, bx0, by0, mw, mh, k))
        if k > 1:
            mask = mask.reduce(k)
        if s.opacity < 0.999:
            mask = mask.point([int(v * s.opacity + 0.5) for v in range(256)])
        canvas.paste(hex_rgb(s.color) + (255,), (bx0, by0, bx1, by1), mask)
    return canvas.convert("RGBA")


def _external(drawing, scale: float, rect, which: str) -> Image.Image:
    svg = to_svg(drawing, scale, rect)
    if which == "cairosvg":
        import cairosvg
        return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert("RGBA")
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = os.path.join(tmp, "in.svg"), os.path.join(tmp, "out.png")
        with open(src, "w", encoding="utf-8") as f:
            f.write(svg)
        if which == "rsvg":
            cmd = ["rsvg-convert", "--format=png", f"--output={dst}", src]
        else:
            cmd = ["resvg", src, dst]
        subprocess.run(cmd, check=True, capture_output=True)
        return Image.open(dst).convert("RGBA").copy()


def rasterize(drawing, scale: float = 1.0, rect=None, which: str | None = None):
    """Rasterise at `scale` pixels per du. Returns (RGBA image, (x0, y0)): pixel (0, 0) is du (x0, y0)."""
    rect = rect or frame_rect(drawing, scale=scale)
    which = which or backend()
    img = _builtin(drawing, scale, rect) if which == "builtin" else _external(drawing, scale, rect, which)
    if img.size != (rect[2], rect[3]):
        img = img.resize((rect[2], rect[3]), Image.LANCZOS)
    return img, (rect[0], rect[1])
