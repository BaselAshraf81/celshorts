"""Sets: every location in depth layers, with two-tone light and background life (Stage 2).
REPLACE the placeholders. Copy patterns from {{SCRIPTS}}/../assets/example/sets.py, never its sets.
Draw every layer as it looks from the set's home camera, in depth-1 units. Rules: set-and-lighting.md."""
from world import PAL
from celkit import Birds, Cam, Set, Smoke, Sway, crack, glint, masonry, moon, planks, split_light, ticks

SUN = 40                      # one light angle for every surface in this set, 25 to 65 degrees from vertical
HOME = (0.0, -820.0, 0.88)    # the camera this set is drawn for
SET_ONE = Set("set one", PAL, light="night", sun=SUN, bounds=(-1050, -2300, 1050, 700), home=HOME)


@SET_ONE.layer("sky", depth=0.15, z=-100, solid=True)
def sky(d):
    d.poly([(-1600, -2800), (1600, -2800), (1600, 1000), (-1600, 1000)], "night.sky")
    with d.part("stars"):
        r = d.r()
        for _ in range(60):
            d.dot(r.uniform(-1500, 1500), r.uniform(-2700, -1000), rad=r.uniform(1.1, 2.0), color="pale", opacity=r.uniform(0.6, 1.0))
    moon(d, 330, -1660, 60, halo=4.2, strength=0.5)


@SET_ONE.layer("back walls", depth=0.8, z=-50)
def back_walls(d):
    x = -1300
    for k, w in enumerate((420, 360, 460, 380, 420, 400)):
        with d.part(f"wall {k}"):
            top = -1350 + (k % 2) * 90
            if k == 1:
                chimney = [(x + 60, top - 110), (x + 130, top - 110), (x + 130, top + 4), (x + 60, top + 4)]
                split_light(d, chimney, "night.lit", "night.shadow", sun=SUN, at=0.5)
                d.contour(chimney, w=4.0, strokes=2)
            wall = [(x, top), (x + w, top), (x + w, 0), (x, 0)]
            P = split_light(d, wall, "night.lit", "night.shadow", sun=SUN, at=0.55)
            if k % 2:
                masonry(d, P, course=42, block=(60, 120), gap=0.3, cracks=0.1, w=2.2)
            else:
                ticks(d, P, spacing=34, angle=80, length=6, w=1.7, cluster=(1, 2), chance=0.55)
                crack(d, x + 60, top + 160, 70, 50)
            win = [(x + w * 0.3, top + 180), (x + w * 0.7, top + 180), (x + w * 0.7, top + 360), (x + w * 0.3, top + 360)]
            d.fill(win, "interior.shaft", jitter=0.4)
            d.ink([(x + w * 0.5, top + 184), (x + w * 0.5, top + 356)], w=2.6, taper=(0.04, 0.04))
            d.contour(win, w=3.6, strokes=2)
            d.contour(wall, w=4.4, strokes=3)
        x += w


@SET_ONE.layer("ground", depth=1.0, z=-20)
def ground(d):
    with d.part("boards"):
        g = [(-1600, -60), (1600, -60), (1600, 1000), (-1600, 1000)]
        P = split_light(d, g, "night.lit", "night.shadow", sun=SUN, at=0.35)
        planks(d, P, width=70, angle=0, grain=0.4, knots=0.2, w=2.2)
        d.ink([(-1600, -58), (1600, -56)], w=4.0, taper=(0.01, 0.01), wobble=0.8)


@SET_ONE.layer("front post", depth=1.35, z=500)
def front_post(d):
    with d.part("post"):
        post = [(560, -900), (640, -900), (652, 900), (548, 900)]
        P = split_light(d, post, "gold.shade", "night.shadow2", sun=SUN, at=0.5)
        planks(d, P, width=40, angle=90, grain=0.5, knots=0.3, w=2.0)
        d.contour(post, w=4.8, strokes=3)


def lantern(d):
    """A lantern hanging from its hook (the pivot, at 0, 0), with its one glint."""
    with d.part("lantern"):
        d.ink([(0, 0), (0, 40)], w=2.2, taper=(0.05, 0.05))
        box = [(-24, 40), (24, 40), (30, 110), (-30, 110)]
        d.fill(box, "interior.shaft", jitter=0.4)
        d.contour(box, w=3.6, strokes=2)
        cap = [(-34, 44), (34, 44), (0, 18)]
        d.fill(cap, "night.shadow2", jitter=0.3)
        d.contour(cap, w=3.2, strokes=2)
        glint(d, 14, 60, 16)


# Something always moves behind the action: at least 2 kinds of life per set.
SET_ONE.life = [
    Birds(y=-1500, x0=-1300, x1=1300, depth=0.3, z=-85, n=3, speed=60, size=14, name="birds"),
    Smoke(-785, -1384, depth=0.8, z=-45, rate=1.0, life=3.4, rise=60, size=28, tone="fog", name="chimney smoke"),
    Sway(lantern, -200, -1040, depth=0.8, z=-44, amp=5, hz=0.45, name="lantern"),
]

# How `cel.py design` shows each set: from its home camera, standing still.
SET_VIEWS = [(SET_ONE, Cam([(0, HOME[0], HOME[1], HOME[2], 0), (1, HOME[0], HOME[1], HOME[2], 0)], creep=(0, 0)))]
