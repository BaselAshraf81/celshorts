"""celkit captions: bold rounded yellow (#ffe21a) with a dark outline, lower middle of frame,
1 to 3 words, timed to the spoken words. Each chunk arrives dim for 3 frames, then goes full.
Burned on after the finish pass so the text stays crisp. Kept clear of faces and hands.
"""
from __future__ import annotations

import os
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .core import CAPTION, INK, hex_rgb

FONT = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "fonts", "Fredoka.ttf")
BREAK = re.compile(r"[.,!?;:\u2014\u2013-]$")


FUNCTION = {"the", "a", "an", "is", "are", "was", "were", "his", "her", "its", "their", "our", "my", "your", "of", "to", "for",
            "and", "but", "or", "in", "on", "at", "by", "with", "from", "as", "that", "this", "be"}


def chunk_words(words, max_words: int = 3, max_chars: int = 16):
    """Group timed words into caption chunks of 1 to 3 words. Breaks after punctuation, never ends a
    chunk on "the" or "is", and never leaves the last word of a sentence alone."""
    chunks, cur = [], []
    i = 0
    while i < len(words):
        cur.append(i)
        text = " ".join(words[j]["word"] for j in cur)
        nxt = words[i + 1]["word"] if i + 1 < len(words) else ""
        full = len(cur) >= max_words or bool(BREAK.search(words[i]["word"])) or (nxt and len(text) + 1 + len(nxt) > max_chars)
        if full and not BREAK.search(words[i]["word"]) and len(cur) >= 2:
            last = re.sub(r"\W", "", words[i]["word"].lower())
            if last in FUNCTION or (nxt and BREAK.search(nxt) and len(cur) >= 3):
                cur.pop()
                i -= 1
        if full or i == len(words) - 1:
            chunks.append(cur)
            cur = []
        i += 1
    out = []
    for k, idx in enumerate(chunks):
        start = words[idx[0]]["start"]
        end = words[chunks[k + 1][0]]["start"] if k + 1 < len(chunks) else words[idx[-1]]["end"] + 0.25
        out.append({"text": " ".join(words[j]["word"] for j in idx), "start": start, "end": end, "words": idx})
    return out


class Captioner:
    def __init__(self, size, fps: int = 30, font_path: str | None = None, color: str = CAPTION, outline: str = INK,
                 rel_size: float = 0.088, band=(0.735, 0.80, 0.665, 0.86, 0.60), dim_frames: int = 3, upper: bool = False):
        self.W, self.H = size
        self.fps = fps
        self.color, self.outline = hex_rgb(color), hex_rgb(outline)
        self.font_path = font_path or FONT
        self.base = int(round(min(self.W, self.H) * rel_size))
        self.band = band if self.H >= self.W else (0.80, 0.86, 0.74, 0.90, 0.68)
        self.dim = dim_frames
        self.upper = upper
        self._fonts = {}
        self._layers = {}
        self._spots = {}

    def font(self, size):
        if size not in self._fonts:
            f = ImageFont.truetype(self.font_path, size)
            try:
                f.set_variation_by_axes([700, 100])
            except Exception:
                pass
            self._fonts[size] = f
        return self._fonts[size]

    def layer(self, text):
        """The caption as an RGBA image, cached per text."""
        if text in self._layers:
            return self._layers[text]
        t = text.upper() if self.upper else text
        size = self.base
        while True:
            f = self.font(size)
            sw = max(2, int(round(size * 0.12)))
            box = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), t, font=f, stroke_width=sw)
            if box[2] - box[0] <= self.W * 0.88 or size < 30:
                break
            size = int(size * 0.92)
        w, h = box[2] - box[0] + 8, box[3] - box[1] + 8
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        dr = ImageDraw.Draw(img)
        dr.text((4 - box[0], 4 - box[1]), t, font=f, fill=self.color + (255,), stroke_width=sw, stroke_fill=self.outline + (255,))
        self._layers[text] = img
        return img

    def place(self, img, keep):
        """Lower-middle spot that keeps the text off faces and hands. keep: an 'L' image of face and
        hand pixels (any size; it is scaled to the frame) or a list of boxes. Tries the band heights,
        then small moves left and right. Returns (x, y, overlap): overlap is the share of the text's
        ink that lands on a face or hand (0.0 is clear)."""
        w, h = img.size
        alpha = np.asarray(img.getchannel("A"), dtype=np.float32) / 255.0
        total = max(alpha.sum(), 1.0)
        K = None
        if isinstance(keep, Image.Image):
            K = keep if keep.size == (self.W, self.H) else keep.resize((self.W, self.H), Image.NEAREST)
            K = np.asarray(K, dtype=np.float32) / 255.0
        best = None
        for frac in self.band:
            for shift in (0.0, -0.12, 0.12, -0.22, 0.22):
                x = int((self.W - w) / 2 + shift * self.W)
                y = int(self.H * frac - h / 2)
                if x < self.W * 0.03 or x + w > self.W * 0.97:
                    continue
                if K is not None:
                    x0, y0, x1, y1 = max(0, x), max(0, y), min(self.W, x + w), min(self.H, y + h)
                    over = float((K[y0:y1, x0:x1] * alpha[y0 - y:y1 - y, x0 - x:x1 - x]).sum() / total)
                else:
                    over = 1.0 if any(x < b[2] and b[0] < x + w and y < b[3] and b[1] < y + h for b in (keep or ())) else 0.0
                if best is None or over < best[2] - 1e-9:
                    best = (x, y, over)
                if over < 0.005:
                    return best
        return best

    def spot(self, chunk, key, keep):
        """Choose where a chunk sits (once per chunk per shot) so it never jumps while showing."""
        k = (chunk["start"], chunk["text"], key)
        if k not in self._spots:
            self._spots[k] = self.place(self.layer(chunk["text"]), keep)
        return self._spots[k]

    def current(self, chunks, t):
        return next((c for c in chunks if c["start"] <= t < c["end"]), None)

    def burn(self, rgb: np.ndarray, chunks, t: float, frame: int, keep=(), key=None):
        """Burn the chunk showing at time t onto the frame. keep: this frame's face and hand mask (or
        boxes). Returns (rgb, info or None); info["clear"] is False when the text covers a face or hand."""
        cur = self.current(chunks, t)
        if not cur:
            return rgb, None
        img = self.layer(cur["text"])
        x, y, _ = self.spot(cur, key, keep)
        over = self.overlap(img, x, y, keep)
        since = frame - int(round(cur["start"] * self.fps))
        alpha = 0.45 if since < self.dim else 1.0
        a = np.asarray(img, dtype=np.float32) / 255.0
        h, w = a.shape[:2]
        x0, y0, x1, y1 = max(0, x), max(0, y), min(self.W, x + w), min(self.H, y + h)
        if x1 <= x0 or y1 <= y0:
            return rgb, None
        src = a[y0 - y:y1 - y, x0 - x:x1 - x]
        dst = rgb[y0:y1, x0:x1].astype(np.float32) / 255.0
        k = src[..., 3:4] * alpha
        out = rgb.copy()
        out[y0:y1, x0:x1] = np.clip((src[..., :3] * k + dst * (1 - k)) * 255 + 0.5, 0, 255).astype(np.uint8)
        return out, {"text": cur["text"], "box": (x, y, x + w, y + h), "clear": over < 0.02, "overlap": round(over, 3),
                     "dim": since < self.dim}

    def overlap(self, img, x, y, keep):
        if not isinstance(keep, Image.Image):
            w, h = img.size
            return 1.0 if any(x < b[2] and b[0] < x + w and y < b[3] and b[1] < y + h for b in (keep or ())) else 0.0
        K = keep if keep.size == (self.W, self.H) else keep.resize((self.W, self.H), Image.NEAREST)
        w, h = img.size
        x0, y0, x1, y1 = max(0, x), max(0, y), min(self.W, x + w), min(self.H, y + h)
        if x1 <= x0 or y1 <= y0:
            return 0.0
        k = np.asarray(K.crop((x0, y0, x1, y1)), dtype=np.float32) / 255.0
        al = np.asarray(img.getchannel("A"), dtype=np.float32)[y0 - y:y1 - y, x0 - x:x1 - x] / 255.0
        return float((k * al).sum() / max(np.asarray(img.getchannel("A"), dtype=np.float32).sum() / 255.0, 1.0))
