"""celkit compare: put a still next to a reference frame at full size and zoomed to pixel level,
and measure what a number can measure. The closeness percentage is still yours to judge."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage


def _luma(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def metrics(img: Image.Image) -> dict:
    im = img.convert("RGB")
    s = 1080.0 / min(im.size)
    if abs(s - 1) > 0.01:
        im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    a = np.asarray(im, dtype=np.float32) / 255.0
    Y = _luma(a)
    dark = Y < 0.22
    out = {}
    if dark.sum() > 200:
        dt = ndimage.distance_transform_edt(dark)
        ridge = (dt == ndimage.maximum_filter(dt, size=3)) & dark & (dt >= 1)
        widths = 2 * dt[ridge] - 1
        out["line width px (median, p90)"] = f"{np.median(widths):.1f}, {np.percentile(widths, 90):.1f}"
        ink = a[dark & (dt >= 1.5)] if (dark & (dt >= 1.5)).sum() > 50 else a[dark]
        c = np.median(ink, axis=0) * 255
        out["ink colour (median dark px)"] = "#%02x%02x%02x" % tuple(int(v) for v in c)
        out["ink share of frame"] = f"{dark.mean() * 100:.1f} percent"
    q = im.resize((im.width // 4, im.height // 4)).quantize(colors=16, method=Image.Quantize.MEDIANCUT)
    hist = sorted(q.histogram()[:16], reverse=True)
    tot = sum(hist) or 1
    cum, n = 0, 0
    for h in hist:
        cum += h
        n += 1
        if cum / tot >= 0.9:
            break
    out["colours covering 90 percent"] = str(n)
    hp = Y - ndimage.gaussian_filter(Y, 1.2)
    flat = ndimage.gaussian_filter(np.abs(ndimage.sobel(Y)), 3) < 0.02
    out["grain in flat areas (std)"] = f"{hp[flat].std() * 255:.2f}" if flat.sum() > 500 else "n/a"
    cb = a[..., 2] - Y
    gy = np.abs(ndimage.sobel(Y, axis=1))
    best, score = 0, -1
    gc = np.abs(ndimage.sobel(cb, axis=1))
    for dx in range(-4, 5):
        sc = float((gy * np.roll(gc, -dx, axis=1)).mean())
        if sc > score:
            best, score = dx, sc
    out["colour-to-line register shift px"] = str(best)
    h, w = Y.shape
    corner = np.mean([Y[:h // 8, :w // 8].mean(), Y[:h // 8, -w // 8:].mean(), Y[-h // 8:, :w // 8].mean(), Y[-h // 8:, -w // 8:].mean()])
    center = Y[h * 3 // 8:h * 5 // 8, w * 3 // 8:w * 5 // 8].mean()
    out["vignette (corner / centre)"] = f"{corner / max(center, 1e-6):.2f}"
    out["black level (1st percentile)"] = "#%02x%02x%02x" % tuple(int(v * 255) for v in np.percentile(a.reshape(-1, 3), 1, axis=0))
    return out


def _busiest(img, box=160):
    a = np.asarray(img.convert("L"), dtype=np.float32)
    e = ndimage.gaussian_filter(np.abs(ndimage.sobel(a)), 20)
    y, x = np.unravel_index(np.argmax(e[box:-box, box:-box]), e[box:-box, box:-box].shape)
    return x + box // 2, y + box // 2


def side_by_side(mine: Image.Image, ref: Image.Image, path: str, zoom: int = 4, box: int = 140):
    H = 960
    a = mine.convert("RGB").resize((int(mine.width * H / mine.height), H), Image.LANCZOS)
    b = ref.convert("RGB").resize((int(ref.width * H / ref.height), H), Image.LANCZOS)
    za = [mine.convert("RGB").crop((x, y, x + box, y + box)).resize((box * zoom, box * zoom), Image.NEAREST) for x, y in [_busiest(mine, box)]]
    zb = [ref.convert("RGB").crop((x, y, x + box, y + box)).resize((box * zoom, box * zoom), Image.NEAREST) for x, y in [_busiest(ref, box)]]
    W = a.width + b.width + za[0].width + 80
    sheet = Image.new("RGB", (W, max(H, za[0].height * 2 + 30) + 60), (24, 18, 15))
    dr = ImageDraw.Draw(sheet)
    sheet.paste(a, (20, 50))
    sheet.paste(b, (40 + a.width, 50))
    sheet.paste(za[0], (60 + a.width + b.width, 50))
    sheet.paste(zb[0], (60 + a.width + b.width, 60 + za[0].height))
    dr.text((20, 18), "yours", fill=(255, 226, 26))
    dr.text((40 + a.width, 18), "reference", fill=(255, 226, 26))
    dr.text((60 + a.width + b.width, 18), f"pixel level x{zoom}: yours (top), reference (bottom)", fill=(255, 226, 26))
    sheet.save(path)
    return path
