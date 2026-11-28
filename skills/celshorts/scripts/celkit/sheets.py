"""celkit sheets: the design sheet (cast heads, poses, hands, sets, locked palette) for stage 2."""
from __future__ import annotations

import math

from PIL import Image, ImageDraw, ImageFont

from .camera import Cam
from .captions import FONT
from .core import hex_rgb
from .render import Compositor, ShotPlan
from .rig import Performance
from .stage import Set
from .story import Actor, Shot


def _font(size, weight=600):
    try:
        f = ImageFont.truetype(FONT, size)
        f.set_variation_by_axes([weight, 100])
        return f
    except Exception:
        return ImageFont.load_default()


def _blank(pal, w=3000, h=3000):
    s = Set("_sheet", pal, light="day")

    @s.layer("paper", depth=1.0, z=-1000, solid=True)
    def paper(d):
        d.poly([(-w, -h), (w, -h), (w, h), (-w, h)], "pale")
    return s


def figure(story, char, act="calm", height_px=900, t=2.5):
    """One posed, finished-looking figure on pale paper (no finish pass: the sheet shows clean lines)."""
    W = int(height_px * 0.8)
    H = height_px
    st = _blank(story.palette)
    a = Actor(char, 0, char.height * 0.5, cues=[(0.0, act)], start=None, cadence=False)
    zoom = H / (char.height * 1.18) * 1080 / min(W, H)
    shot = Shot("_fig", st, "MEDIUM", Cam([(0, 0, 0, zoom, 0), (1, 0, 0, zoom, 0)], creep=(0, 0)), actors=[a], seconds=5)
    sp = ShotPlan(shot, 0)
    sp.start, sp.end, sp.f0, sp.f1 = 0.0, 5.0, 0, 150
    sp.perfs = [Performance(char, [(0.0, act)], seed_key="sheet", cadence=False)]
    old = story.size
    story.size = (W, H)
    comp = Compositor(story, None)
    comp.W, comp.H = W, H
    rgb, _ = comp.compose(sp, t * story.fps)
    story.size = old
    import numpy as np
    return Image.fromarray(np.clip(rgb * 255 + 0.5, 0, 255).astype("uint8"))


def head(story, char, variant, px=360):
    part = char.parts["head"]
    from .cache import Cache
    from .raster import rasterize
    from .ink import Drawing
    d = Drawing(story.palette, ppu=1.0, name=f"{char.name}/head/{variant}")
    part.fn(d, variant)
    x0, y0, x1, y1 = d.bounds()
    sc = px / max(x1 - x0, y1 - y0)
    d2 = Drawing(story.palette, ppu=sc, name=f"{char.name}/head/{variant}")
    part.fn(d2, variant)
    img, _ = rasterize(d2, scale=sc)
    bg = Image.new("RGBA", img.size, hex_rgb(story.palette["pale"]) + (255,))
    return Image.alpha_composite(bg, img).convert("RGB")


def design_sheet(story, cast, sets, path, acts=("calm", "smug", "shock", "anger")):
    """cast: list of Char. sets: list of (Set, Cam) wide views."""
    pal = story.palette
    rows = []
    for ch in cast:
        heads = [(v, head(story, ch, v)) for v in ch.heads()] if "head" in ch.parts else []
        figs = [(a, figure(story, ch, a, 620)) for a in acts if a in ch.acts]
        rows.append((ch, heads, figs))
    set_imgs = []
    for st, cam in sets:
        shot = Shot("_set", st, "WIDE", cam, seconds=5)
        sp = ShotPlan(shot, 0)
        sp.start, sp.end, sp.f0, sp.f1 = 0.0, 5.0, 0, 150
        old = story.size
        story.size = (540, 960)
        comp = Compositor(story, None)
        comp.W, comp.H = 540, 960
        rgb, _ = comp.compose(sp, 60.0)
        story.size = old
        import numpy as np
        set_imgs.append((st.name, Image.fromarray(np.clip(rgb * 255 + 0.5, 0, 255).astype("uint8"))))
    W = 2400
    hrow = 360 + 60
    frow = 620 + 60
    H = 260 + len(rows) * (2 * hrow + frow + 60) + (1100 if set_imgs else 0)
    sheet = Image.new("RGB", (W, H), (28, 21, 17))
    dr = ImageDraw.Draw(sheet)
    dr.text((40, 30), f"{story.title}: design sheet", fill=(255, 226, 26), font=_font(48, 700))
    x = 40
    for name in list(pal.base) + ["skin.shade", "skin.light", "eye"]:
        dr.rectangle([x, 110, x + 150, 180], fill=hex_rgb(pal[name]))
        dr.text((x, 186), name, fill=(230, 220, 200), font=_font(20, 700))
        dr.text((x, 210), pal[name], fill=(200, 190, 175), font=_font(18))
        x += 190
    y = 250
    for ch, heads, figs in rows:
        dr.text((40, y), f"{ch.name}  ({'lead' if ch.lead else 'extra'})", fill=(240, 230, 210), font=_font(30, 700))
        y += 44
        x = 40
        for v, im in heads:
            im = im.resize((int(im.width * 300 / max(im.size)), int(im.height * 300 / max(im.size))), Image.LANCZOS)
            if x + im.width > W - 40:
                x = 40
                y += 340
            sheet.paste(im, (x, y))
            dr.text((x, y + im.height + 4), v, fill=(200, 190, 175), font=_font(20))
            x += im.width + 20
        y += 350
        x = 40
        for a, im in figs:
            sheet.paste(im, (x, y))
            dr.text((x, y + im.height + 4), a, fill=(200, 190, 175), font=_font(20))
            x += im.width + 24
        y += frow + 20
    x = 40
    for name, im in set_imgs:
        sheet.paste(im, (x, y))
        dr.text((x, y + im.height + 4), name, fill=(200, 190, 175), font=_font(22))
        x += im.width + 30
    sheet = sheet.crop((0, 0, W, min(H, y + (1000 if set_imgs else 0))))
    sheet.save(path)
    return path
