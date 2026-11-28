"""celkit: the reusable kit for hand-inked cel cartoon shorts drawn entirely in code.

    import sys; sys.path.insert(0, "<skill-dir>/scripts")
    from celkit import *

Write the story file from these parts, never from scratch: Palette, Char (parts and variants),
Set (depth layers), Cam, Actor, Prop, Shot, Story. Draw with d.fill / d.ink / d.fine / d.contour and
the anatomy and texture helpers. Render with `python <skill-dir>/scripts/cel.py`.
"""
from . import anatomy, texture
from .anatomy import (bags, barbed, brow, crows_feet, ear, eye, fold, forehead_lines, hair_mass, hand, jaw_drop, moustache, mouth,
                      nose, parse_variant)
from .camera import Cam
from .core import (INK, INK_RED, Palette, apply, blob, catmull_rom, chain, ellipse, mirror_x, mix, rng, rotate, scale, set_seed,
                   translate)
from .ink import Drawing
from .rig import ACTS, Char
from .stage import Birds, Fog, Motes, Set, Smoke, Sway, Twinkle, cast_shadow, moon, split_light
from .story import Actor, Prop, Shot, Story
from .texture import (crack, dash_rows, dots, florals, fur_edge, glint, masonry, medallions, planks, plaid, pores, scrolls, stubble,
                      ticks)

__all__ = [n for n in dir() if not n.startswith("_")]
