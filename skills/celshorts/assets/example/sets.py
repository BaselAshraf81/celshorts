"""Example sets: the harbour street under the empty bell tower, and the quay looking out to sea.

Every layer is drawn as it looks from the set's home camera (home=), in depth-1 units. The kit
scales each depth so the layers line up there and slide past each other when the camera moves.
Moonlight comes from the upper left in both sets: lit faces are salmon, shadow faces cobalt, and
one hard diagonal at sun=38 degrees splits every surface.
"""
from world import PAL

from celkit import (Birds, Cam, Fog, Set, Smoke, Sway, Twinkle, cast_shadow, crack, dash_rows, ellipse, masonry, moon, planks, split_light,
                    ticks)

SUN = 38

# ======================================================================== shared pieces
def night_sky(d, moon_at, seed_name):
    d.poly([(-1600, -2800), (1600, -2800), (1600, 1000), (-1600, 1000)], "night.sky")
    with d.part(seed_name, "stars"):
        r = d.r()
        for _ in range(70):
            x, y = r.uniform(-1500, 1500), r.uniform(-2700, -900)
            if r.random() < 0.72:
                d.dot(x, y, rad=r.uniform(1.1, 2.1), color="pale", opacity=r.uniform(0.6, 1.0))
            else:
                d.tick(x, y, 0, length=9, w=1.5, bend=0, color="pale")
                d.tick(x, y, 90, length=9, w=1.5, bend=0, color="pale")
    moon(d, *moon_at, halo=4.2, strength=0.5)


def window(d, x, y, w, h, lit=True):
    """A window with a lit or dark pane, crossed mullions, a sill and the hard shadow under it."""
    pane = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    d.fill(pane, "interior.shaft" if lit else "night.shadow2", jitter=0.5)
    if lit:
        with d.clipped(pane):
            d.poly([(x + w * 0.55, y), (x + w, y), (x + w, y + h), (x + w * 0.2, y + h)], "skin.light", opacity=0.55)
    d.ink([(x + w / 2, y + 3), (x + w / 2, y + h - 3)], w=2.8, taper=(0.04, 0.04))
    d.ink([(x + 3, y + h * 0.45), (x + w - 3, y + h * 0.45)], w=2.6, taper=(0.04, 0.04))
    d.contour(pane, w=3.8, strokes=2)
    sill = [(x - 10, y + h), (x + w + 10, y + h), (x + w + 10, y + h + 11), (x - 10, y + h + 11)]
    d.fill(sill, "night.lit", jitter=0.4)
    cast_shadow(d, [(x - 10, y + h + 11), (x + w + 10, y + h + 11), (x + w + 2, y + h + 30), (x - 2, y + h + 30)], "night.shadow2", 0.8)
    d.contour(sill, w=3.0, strokes=2)


def door(d, x, y, w, h):
    leaf = [(x, y + h), (x, y + w * 0.5), (x + w * 0.5, y), (x + w, y + w * 0.5), (x + w, y + h)]
    P = split_light(d, leaf, "gold.shade", "night.shadow2", sun=SUN, at=0.3)
    planks(d, P, width=26, angle=90, grain=0.4, knots=0.2, w=2.0)
    d.contour(leaf, w=4.0, strokes=2)
    d.dot(x + w * 0.8, y + h * 0.55, rad=3.2, color="gold")


def wall(d, poly, kind, at=0.55):
    """One house front: two flat light tones split by the moon diagonal, then the surface marks."""
    P = split_light(d, poly, "night.lit", "night.shadow", sun=SUN, at=at)
    if kind == "stone":
        masonry(d, P, course=40, block=(56, 120), gap=0.3, cracks=0.1, w=2.2)
    elif kind == "wood":
        planks(d, P, width=46, angle=0, grain=0.45, knots=0.2, w=2.2)
    else:  # plaster: sparse ticks and a few branching cracks where it has flaked
        ticks(d, P, spacing=34, angle=80, length=6, w=1.7, cluster=(1, 2), chance=0.55)
        x0, y0 = min(p[0] for p in poly), min(p[1] for p in poly)
        crack(d, x0 + 60, y0 + 140, 70, 50)
    d.contour(poly, w=4.4, strokes=3)
    return P


def roof(d, x0, x1, eave, peak):
    """Gabled roof: shingle dashes in rows, lit on the moon side."""
    pts = [(x0 - 26, eave + 6), ((x0 + x1) / 2, peak), (x1 + 26, eave + 6), (x1 + 26, eave + 28), (x0 - 26, eave + 28)]
    P = split_light(d, pts, "night.shadow", "night.shadow2", sun=SUN, at=0.5)
    dash_rows(d, P, row=15, dash=11, gap=7, angle=0, w=1.8, opacity=0.85)
    d.contour(pts, w=4.6, strokes=3)


# ======================================================================== the harbour street (night)
STREET_HOME = (0.0, -820.0, 0.88)
STREET = Set("harbour street", PAL, light="night", sun=SUN, bounds=(-1050, -2350, 1050, 700), home=STREET_HOME)


@STREET.layer("sky", depth=0.15, z=-100, solid=True)
def street_sky(d):
    night_sky(d, (-300, -1620, 64), "street")


@STREET.layer("far roofs", depth=0.4, z=-90)
def street_far(d):
    with d.part("far roofs"):
        r = d.r()
        x = -1600.0
        line = [(-1600, 400)]
        lights = []
        while x < 1600:
            w = r.uniform(90, 170)
            top = r.uniform(-1290, -1160)
            line += [(x, top + 30), (x + w * 0.5, top - r.uniform(30, 70)), (x + w, top + 30)]
            if r.random() < 0.45:
                lights.append((x + w * r.uniform(0.25, 0.6), top + r.uniform(60, 140)))
            x += w
        line += [(1600, 400)]
        d.fill(line, "night.shadow2", jitter=0.6)
        d.ink(line[1:-1], w=3.0, taper=(0.02, 0.02), wobble=0.7)
        for (lx, ly) in lights:
            d.fill([(lx, ly), (lx + 16, ly), (lx + 16, ly + 22), (lx, ly + 22)], "interior.shaft", jitter=0.3)


@STREET.layer("bell tower", depth=0.7, z=-60)
def street_tower(d):
    with d.part("tower shaft"):
        shaft = [(178, -1340), (442, -1340), (456, 200), (164, 200)]
        P = wall(d, shaft, "stone", at=0.62)
        crack(d, 250, -1060, 75, 70)
        crack(d, 400, -700, 110, 50)
    with d.part("belfry"):
        bel = [(150, -1580), (470, -1580), (470, -1330), (150, -1330)]
        B = split_light(d, bel, "night.lit", "night.shadow", sun=SUN, at=0.64)
        masonry(d, B, course=36, block=(50, 100), gap=0.35, cracks=0.05, w=2.0)
        arch = [(230, -1345), (230, -1470)] + [(310 + 80 * c, -1470 - 70 * s) for c, s in
                                               [(-1, 0), (-0.87, 0.5), (-0.5, 0.87), (0, 1), (0.5, 0.87), (0.87, 0.5), (1, 0)]] + [(390, -1345)]
        d.fill(arch, "night.sky", jitter=0.4)
        with d.clipped(arch):  # the inside of the far wall of the belfry, in shadow
            d.poly([(330, -1560), (420, -1560), (420, -1330), (300, -1330)], "night.shadow2", 0.6)
        d.contour(arch, w=4.2, strokes=2)
        d.contour(bel, w=4.6, strokes=3)
        beam = [(236, -1506), (384, -1506), (384, -1486), (236, -1486)]   # the yoke: nothing hangs from it now
        d.fill(beam, "gold.shade", jitter=0.4)
        d.ink(beam + [beam[0]], w=3.4, taper=(0.03, 0.03))
        d.ink([(310, -1486), (310, -1474)], w=3.6, taper=(0.05, 0.3))
        sill = [(140, -1342), (480, -1342), (480, -1322), (140, -1322)]
        d.fill(sill, "night.lit", jitter=0.4)
        d.contour(sill, w=3.2, strokes=2)
    with d.part("spire"):
        sp = [(126, -1574), (494, -1574), (318, -1900)]
        S = split_light(d, sp, "night.shadow", "night.shadow2", sun=SUN, at=0.52)
        dash_rows(d, S, row=15, dash=10, gap=7, angle=0, w=1.8, opacity=0.85)
        d.contour(sp, w=4.6, strokes=3)
        d.ink([(318, -1900), (318, -1975)], w=3.4, taper=(0.05, 0.05))
        d.fill(ellipse(318, -1985, 11, 11, 12), "gold", jitter=0.3)
        d.ink(ellipse(318, -1985, 11, 11, 12), w=2.4, closed=True)


HOUSES = [(-1600, -900, -1250, "plaster", -1390), (-900, -420, -1330, "stone", -1480), (-420, 60, -1200, "wood", -1330),
          (60, 560, -1280, "plaster", -1420), (560, 1020, -1180, "stone", -1300), (1020, 1600, -1300, "wood", -1440)]


@STREET.layer("houses", depth=0.85, z=-40)
def street_houses(d):
    for i, (x0, x1, eave, kind, peak) in enumerate(HOUSES):
        with d.part("house", i):
            wall(d, [(x0, eave), (x1, eave), (x1, 260), (x0, 260)], kind, at=0.58)
            if i == 1:  # chimney on the stone house; the smoke is set life
                ch = [(-560, -1500), (-492, -1500), (-492, -1330), (-560, -1330)]
                split_light(d, ch, "night.lit", "night.shadow", sun=SUN, at=0.6)
                d.contour(ch, w=4.0, strokes=2)
            roof(d, x0, x1, eave, peak)
            w = x1 - x0
            for row in range(2):
                for col in range(2):
                    wx = x0 + w * (0.2 + 0.42 * col)
                    wy = eave + 130 + row * 330
                    window(d, wx, wy, w * 0.2, 150, lit=(i + row + col) % 3 != 0)
            door(d, x0 + w * 0.58, -280, w * 0.2, 280)
    with d.part("sign bracket"):
        d.ink([(600, -1010), (700, -1010)], w=4.2, taper=(0.03, 0.08))
        d.ink([(604, -1010), (650, -1052)], w=2.6, taper=(0.05, 0.05))


@STREET.layer("street", depth=1.0, z=-20)
def street_ground(d):
    with d.part("cobbles"):
        g = [(-1600, -70), (1600, -70), (1600, 1000), (-1600, 1000)]
        P = split_light(d, g, "night.lit", "night.shadow", sun=SUN, at=0.32)
        ticks(d, P, spacing=30, angle=0, length=16, w=2.0, cluster=(1, 1), chance=0.85)
        ticks(d, P, spacing=44, angle=0, length=9, w=1.6, cluster=(1, 2), chance=0.5)
        d.ink([(-1600, -68), (1600, -66)], w=4.0, taper=(0.01, 0.01), wobble=0.8)
        d.ink([(-1600, -40), (1600, -38)], w=2.4, taper=(0.01, 0.01), wobble=0.8, opacity=0.8)
    with d.part("puddle"):
        pud = ellipse(240, 300, 150, 26, 22)
        d.fill(pud, "night.shadow2", jitter=0.8)
        d.contour(pud, w=3.0, strokes=2)
        for k in range(3):
            d.tick(214 + k * 26, 296 + k * 5, 0, length=14, w=2.4, bend=0.1, color="moon")
    with d.part("lamp"):
        post = [(-482, 0), (-458, 0), (-462, -1080), (-478, -1080)]
        d.fill(post, "night.shadow2", jitter=0.3)
        d.contour(post, w=3.8, strokes=2)
        foot = [(-506, 0), (-434, 0), (-444, -40), (-496, -40)]
        d.fill(foot, "night.shadow2", jitter=0.3)
        d.contour(foot, w=3.6, strokes=2)
        d.ink([(-470, -1080), (-430, -1110), (-410, -1100)], w=3.2, taper=(0.05, 0.3))
        box = [(-506, -1200), (-434, -1200), (-424, -1090), (-516, -1090)]
        d.fill(box, "interior.shaft", jitter=0.4)
        with d.clipped(box):
            d.poly([(-470, -1220), (-400, -1220), (-400, -1080), (-480, -1080)], "skin.light", 0.7)
        d.ink([(-470, -1196), (-470, -1094)], w=2.4, taper=(0.04, 0.04))
        d.contour(box, w=3.8, strokes=2)
        cap = [(-524, -1196), (-416, -1196), (-470, -1240)]
        d.fill(cap, "night.shadow2", jitter=0.3)
        d.contour(cap, w=3.6, strokes=2)


@STREET.layer("barrel", depth=1.4, z=500)
def street_barrel(d):
    with d.part("barrel"):
        body = [(-660, 120), (-470, 120), (-440, 260), (-470, 420), (-660, 420), (-690, 260)]
        P = split_light(d, body, "gold.shade", "night.shadow2", sun=SUN, at=0.45)
        planks(d, P, width=34, angle=90, grain=0.5, knots=0.3, w=2.2)
        for y in (160, 370):
            hoop = [(-684, y - 12), (-446, y - 12), (-446, y + 12), (-684, y + 12)]
            with d.clipped(P):
                d.fill(hoop, "night.shadow2", jitter=0.4)
                d.ink([(-690, y - 12), (-440, y - 12)], w=2.6, taper=(0.02, 0.02))
                d.ink([(-690, y + 12), (-440, y + 12)], w=2.6, taper=(0.02, 0.02))
        d.contour(body, w=4.8, strokes=3)
        lid = ellipse(-565, 120, 96, 18, 18)
        d.fill(lid, "night.lit", jitter=0.4)
        d.contour(lid, w=3.8, strokes=2)


def bell_rope(d):
    """The rope end left on the yoke where the bell hung. Pivot at the hook."""
    with d.part("rope"):
        body = [(-5, 0), (5, 0), (7, 150), (-3, 152)]
        d.fill(body, "gold.shade", jitter=0.4)
        d.ink([(-5, 0), (-4, 75), (-3, 152)], w=2.4, taper=(0.03, 0.1))
        d.ink([(5, 0), (6, 75), (7, 150)], w=2.4, taper=(0.03, 0.1))
        for y in range(10, 140, 13):
            d.tick(1, y, 35, length=8, w=1.6)
        for a in (70, 90, 110, 125):
            d.tick(2, 160, a, length=14, w=1.8, bend=0.3)


def fish_sign(d):
    """A fishmonger's board on two chains, swinging. Pivot at the bracket."""
    from cast import fish
    with d.part("sign"):
        d.ink([(-46, 0), (-46, 34)], w=2.2, taper=(0.05, 0.05))
        d.ink([(46, 0), (46, 34)], w=2.2, taper=(0.05, 0.05))
        board = [(-70, 34), (70, 34), (70, 110), (-70, 110)]
        B = split_light(d, board, "gold.shade", "night.shadow2", sun=SUN, at=0.6)
        planks(d, B, width=20, angle=0, grain=0.3, knots=0.0, w=1.8)
        d.contour(board, w=4.0, strokes=2)
    with d.warped(lambda P: P * 0.55 + (-44, 74)):
        fish(d)


STREET.life = [
    Birds(y=-1520, x0=-1300, x1=1300, depth=0.3, z=-85, n=3, speed=60, size=15, name="gulls"),
    Smoke(-526, -1510, depth=0.85, z=-45, rate=1.0, life=3.6, rise=70, size=30, tone="fog", name="chimney smoke"),
    Sway(bell_rope, 310, -1474, depth=0.7, z=-59, amp=6, hz=0.42, name="bell rope"),
    Sway(fish_sign, 650, -1010, depth=0.85, z=-39, amp=7, hz=0.55, name="fish sign"),
    Twinkle(-470, -1150, depth=1.0, z=-19, size=20, period=1.3, name="lamp glint"),
    Fog(y=-660, x0=-1500, x1=1500, depth=0.8, z=-30, speed=30, height=95, opacity=0.5, start="w:fog", name="fog behind"),
    Fog(y=-110, x0=-1500, x1=1500, depth=1.15, z=400, speed=44, height=70, opacity=0.6, start="w:fog", name="fog in front"),
]


# ======================================================================== the quay (night, looking out to sea)
QUAY_HOME = (0.0, -700.0, 0.9)
QUAY = Set("quay", PAL, light="night", sun=SUN, bounds=(-1050, -2200, 1050, 750), home=QUAY_HOME)
HORIZON = -800


@QUAY.layer("sky", depth=0.15, z=-100, solid=True)
def quay_sky(d):
    night_sky(d, (250, -1430, 56), "quay")


@QUAY.layer("sea", depth=0.4, z=-80)
def quay_sea(d):
    with d.part("sea"):
        sea = [(-1600, HORIZON), (1600, HORIZON), (1600, 1000), (-1600, 1000)]
        P = d.fill(sea, "night.shadow2", jitter=0.3)
        with d.clipped(P):
            d.poly([(-1600, HORIZON + 160), (1600, HORIZON + 60), (1600, 1000), (-1600, 1000)], "night.shadow")
        ticks(d, P, spacing=40, angle=0, length=12, w=1.8, cluster=(1, 2), color="blue.light", opacity=0.7, chance=0.7)
        d.ink([(-1600, HORIZON), (1600, HORIZON)], w=2.4, taper=(0.01, 0.01), wobble=0.4)
    with d.part("moon path"):
        r = d.r()
        y = HORIZON + 14
        while y < 700:
            spread = 20 + (y - HORIZON) * 0.16
            for _ in range(2):
                x = 238 + r.uniform(-spread, spread)
                d.tick(x, y, 0, length=10 + (y - HORIZON) * 0.03, w=2.2, bend=0.15, color="moon")
            y += 16 + (y - HORIZON) * 0.04
    with d.part("headland"):
        hill = [(-1600, HORIZON + 2), (-1600, -960), (-1180, -1010), (-860, -930), (-620, -880), (-420, HORIZON + 2)]
        d.fill(hill, "night.shadow2", jitter=0.6)
        d.ink(hill[1:], w=3.0, taper=(0.02, 0.4), wobble=0.6)


@QUAY.layer("breakwater", depth=0.7, z=-40)
def quay_breakwater(d):
    with d.part("breakwater"):
        face = [(160, -770), (1600, -800), (1600, -560), (130, -560)]
        P = split_light(d, face, "night.lit", "night.shadow", sun=SUN, at=0.2)
        masonry(d, P, course=34, block=(60, 130), gap=0.3, cracks=0.08, w=2.1)
        d.contour(face, w=4.4, strokes=3)
        top = [(150, -790), (1600, -822), (1600, -798), (160, -770)]
        d.fill(top, "night.lit", jitter=0.4)
        d.contour(top, w=3.4, strokes=2)
        for x in (420, 760, 1100):
            b = [(x - 16, -780 - x * 0.02), (x + 16, -780 - x * 0.02), (x + 14, -818 - x * 0.02), (x - 14, -818 - x * 0.02)]
            d.fill(b, "night.shadow2", jitter=0.3)
            d.contour(b, w=3.0, strokes=2)
        for x in range(170, 1500, 70):  # foam ticks where the sea meets the stone
            d.tick(x, -556, 0, length=16, w=2.2, bend=0.3, color="pale")


@QUAY.layer("quay", depth=1.0, z=-20)
def quay_deck(d):
    with d.part("deck"):
        deck = [(-1600, -60), (1600, -60), (1600, 1000), (-1600, 1000)]
        P = split_light(d, deck, "night.lit", "night.shadow", sun=SUN, at=0.4)
        planks(d, P, width=64, angle=0, grain=0.55, knots=0.25, w=2.3)
        edge = [(-1600, -96), (1600, -96), (1600, -56), (-1600, -56)]
        d.fill(edge, "night.shadow2", jitter=0.4)
        d.ink([(-1600, -96), (1600, -96)], w=3.8, taper=(0.01, 0.01), wobble=0.6)
        d.ink([(-1600, -56), (1600, -56)], w=3.2, taper=(0.01, 0.01), wobble=0.6)
    with d.part("bollard"):
        b = [(330, -40), (430, -40), (420, -160), (440, -190), (320, -190), (340, -160)]
        split_light(d, b, "night.shadow", "night.shadow2", sun=SUN, at=0.45)
        d.contour(b, w=4.2, strokes=2)
        d.fill(ellipse(380, -190, 60, 12, 16), "night.lit", jitter=0.3)
        d.contour(ellipse(380, -190, 60, 12, 16), w=3.2, strokes=2)
        rope = [(372, -110), (300, -80), (180, -30), (60, 10), (-80, 30)]
        d.ink(rope, w=7.5, taper=(0.02, 0.02), wobble=0.6)
        d.ink(rope, w=4.0, taper=(0.03, 0.03), wobble=0.6, color="gold.shade")
        for k in range(1, 12):
            x = 372 - k * 38
            d.tick(x, -112 + k * 12.5, 40, length=6, w=1.6)


@QUAY.layer("crate", depth=1.4, z=500)
def quay_crate(d):
    with d.part("crate"):
        c = [(-700, 140), (-440, 120), (-420, 420), (-700, 430)]
        P = split_light(d, c, "gold.shade", "night.shadow2", sun=SUN, at=0.5)
        planks(d, P, width=40, angle=0, grain=0.5, knots=0.3, w=2.2)
        d.ink([(-700, 140), (-420, 420)], w=3.4, taper=(0.03, 0.03))
        d.contour(c, w=4.8, strokes=3)


def ship(d):
    """The son's ship: small, far out, one lantern lit. Pivot at the waterline."""
    with d.part("ship"):
        hull = [(-70, -18), (70, -18), (52, 6), (-58, 6)]
        d.fill(hull, "night.shadow2", jitter=0.4)
        d.contour(hull, w=3.0, strokes=2)
        d.ink([(-6, -18), (-4, -150)], w=3.0, taper=(0.05, 0.1))
        sail = [(-2, -142), (52, -40), (-2, -34)]
        split_light(d, sail, "fog", "night.shadow", sun=SUN, at=0.7)
        d.contour(sail, w=2.8, strokes=2)
        jib = [(-8, -132), (-8, -36), (-58, -36)]
        d.fill(jib, "fog", jitter=0.4)
        d.contour(jib, w=2.8, strokes=2)
        d.fill(ellipse(-4, -156, 7, 7, 10), "gold", jitter=0.2)
        d.ink(ellipse(-4, -156, 7, 7, 10), w=2.0, closed=True)
        for x in (-46, 0, 40):
            d.tick(x, 14, 0, length=14, w=2.0, color="pale")


QUAY.life = [
    Sway(ship, -160, -806, depth=0.42, z=-75, amp=2.5, hz=0.32, bob=5, name="ship"),
    Twinkle(-164, -962, depth=0.42, z=-74, size=16, period=1.1, name="ship lantern"),
    Fog(y=-850, x0=-1500, x1=1500, depth=0.45, z=-70, speed=16, height=60, opacity=0.45, name="fog bank"),
    Fog(y=-230, x0=-1500, x1=1500, depth=1.1, z=300, speed=36, height=80, opacity=0.55, name="fog on the quay"),
    Birds(y=-1300, x0=-1300, x1=1300, depth=0.3, z=-85, n=2, speed=50, size=13, name="gulls"),
]


# ======================================================================== the wide views for the design sheet
SET_VIEWS = [
    (STREET, Cam([(0, STREET_HOME[0], STREET_HOME[1], STREET_HOME[2], 0), (1, STREET_HOME[0], STREET_HOME[1], STREET_HOME[2], 0)], creep=(0, 0))),
    (QUAY, Cam([(0, QUAY_HOME[0], QUAY_HOME[1], QUAY_HOME[2], 0), (1, QUAY_HOME[0], QUAY_HOME[1], QUAY_HOME[2], 0)], creep=(0, 0))),
]
