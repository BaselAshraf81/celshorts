"""Example cast: Ormond the watchman (huge, square jaw, black walrus moustache, gold tooth, flat cap)
and Mags the fishwife (thin, long nose, plaid headscarf). Two builds, two silhouettes."""
from world import PAL

from celkit import (Char, brow, crows_feet, dash_rows, ear, ellipse, eye, fold, florals, glint, hair_mass, hand, jaw_drop, medallions,
                    moustache, mouth, nose, parse_variant, plaid, pores, stubble, ticks)

# ======================================================================== Ormond, the watchman (lead)
ORMOND = Char("ormond", PAL, lead=True, height=1010)
FX = 20  # his features sit toward screen right, where Mags stands


@ORMOND.part("body", z=0)
def ormond_body(d, v):
    with d.part("boots"):
        for s in (-1, 1):
            leg = [(s * 30, -250), (s * 128, -250), (s * 122, -48), (s * 40, -48)]
            d.fill(leg, "blue.shade")
            d.contour(leg, w=4.2, strokes=2)
            boot = [(s * 20, -60), (s * 140, -64), (s * 168, -18), (s * 160, 4), (s * 14, 4)]
            d.fill(boot, "ink")
            d.ink([(s * 40, -40), (s * 120, -44)], w=1.6, color="inkred", opacity=0.8)
    with d.part("coat"):
        coat = [(-205, -560), (-70, -598), (70, -598), (205, -560), (262, -330), (282, -140), (200, -118), (0, -128), (-200, -118), (-282, -140), (-262, -330)]
        P = d.fill(coat, "blue")
        with d.clipped(P):
            d.poly([(-320, -640), (-120, -640), (-175, -60), (-320, -60)], "blue.shade")
            d.poly([(-40, -300), (300, -360), (300, -250), (-40, -215)], "blue.shade")
        dash_rows(d, coat, row=12, dash=7, gap=6, angle=-6, w=1.7, opacity=0.8)
        d.contour(coat, w=4.8, strokes=3)
        d.ink([(12, -590), (0, -330), (18, -128)], w=3.2)
        belt = [(-268, -285), (268, -285), (272, -232), (-272, -232)]
        d.fill(belt, "blue.shade", jitter=0.6)
        d.ink(belt + [belt[0]], w=3.4, taper=(0.03, 0.03))
        buckle = [(-26, -296), (34, -296), (34, -222), (-26, -222)]
        d.fill(buckle, "gold")
        d.ink(buckle + [buckle[0]], w=3.2, taper=(0.03, 0.03))
        for k in range(4):
            y = -545 + k * 88
            if -300 < y < -220:
                continue
            b = ellipse(48, y, 15, 15, 14)
            d.fill(b, "gold")
            d.ink(b, w=2.6, closed=True)
            d.dot(44, y - 3, rad=1.8)
        ticks(d, [(-250, -170), (250, -170), (270, -130), (-270, -130)], spacing=18, angle=100, length=6, w=1.8)


@ORMOND.part("collar", parent="body", at=(0, -578), z=5)
def ormond_collar(d, v):
    with d.part("neck"):
        neck = [(-112, -40), (112, -40), (120, 24), (-120, 24)]
        d.fill(neck, "skin.shade")
    with d.part("lapels"):
        for s in (-1, 1):
            lap = [(s * 30, 30), (s * 190, -10), (s * 215, -95), (s * 150, -60), (s * 70, -18)]
            d.fill(lap, "blue.shade" if s < 0 else "blue")
            dash_rows(d, lap, row=10, dash=6, gap=5, angle=s * 20, w=1.6, opacity=0.8)
            d.contour(lap, w=4.4, strokes=2)


def _ormond_head(d, v):
    expr, mods = parse_variant(v)
    shock = expr == "shock"
    drop = {"shock": 92, "anger": 16, "joy": 20, "smug": 10}.get(expr, 0)
    mx, my = FX + 10, -122
    jaw = jaw_drop(mx, my + 8, drop, 175)
    skull = [(0, 0), (112, -14), (176, -66), (200, -150), (186, -238), (132, -306), (38, -334), (-62, -328), (-152, -292), (-194, -222),
             (-204, -140), (-176, -60), (-112, -14)]
    with d.part("skull"):
        with d.warped(jaw):
            P = d.fill(skull, "skin")
            with d.clipped(P):
                d.poly([(-240, -360), (-120, -360), (-150, -230), (-138, -120), (-96, -40), (-60, 40), (-240, 40)], "skin.shade")
                d.fill(ellipse(124, -150, 40, 24, 14, rot=-20), "skin.light", jitter=0.5)
                d.fill(ellipse(FX + 30, -34, 34, 14, 12), "skin.light", jitter=0.4)
            d.contour(skull, w=4.9, strokes=3)
            fold(d, [(-86, -168), (-104, -108), (-88, -50)], w=3.3)
            fold(d, [(FX + 110, -166), (FX + 128, -104), (FX + 108, -48)], w=3.3)
            fold(d, [(-74, -36), (FX, -18), (FX + 96, -38)], w=2.8)
            stubble(d, [(-118, -96), (FX + 150, -96), (FX + 128, -40), (FX + 10, -16), (-104, -34)], spacing=8)
            pores(d, 128, -140, 28, 18, n=6)
            pores(d, -118, -132, 24, 16, n=5)
    ear(d, -198, -178, 72, side=-1, skin="skin.shade")
    ear(d, 200, -178, 72, side=1)
    for s in (-1, 1):
        eye(d, FX + s * 38, -206, 32, v, side=s, skin="skin" if s > 0 else "skin.shade", bags=2)
        brow(d, FX + s * 42, -250 - (18 if shock else 0), 60, v, side=s, color="ink", thick=0.26)
    crows_feet(d, FX + 70, -206, side=1)
    nose(d, FX, -212, 108, 98 if expr != "anger" else 112, "bulb", side=1)
    mv = {"smug": "joy", "joy": "joy", "blink": "neutral"}.get(expr, expr)
    opn = {"smug": 0.16, "joy": 0.3}.get(expr)
    with d.warped(jaw):
        mouth(d, mx, my, 150 if expr in ("smug", "joy") else 118, mv, open=opn, smile=0.75 if expr in ("smug", "joy") else None, gold=(2,))
    droop = {"smug": 0.22, "joy": 0.2, "shock": 0.7, "anger": 0.5}.get(expr, 0.5)
    moustache(d, FX + 6, -126, 196, droop=droop, thick=0.3, color="ink")
    with d.part("cap"):
        lift = -64 if shock else 0
        tilt = 8 if shock else 0
        crown = [(-158, -300 + lift), (-126, -398 + lift), (30, -436 + lift + tilt), (158, -402 + lift + tilt), (184, -300 + lift + tilt)]
        brim = [(-196, -304 + lift), (204, -304 + lift + tilt), (218, -276 + lift + tilt), (-206, -274 + lift)]
        if not shock:
            d.poly([(-186, -278), (196, -278), (176, -252), (-176, -254)], "skin.shade")
        hair_mass(d, [(-202, -280), (-150, -284), (-160, -226), (-204, -238)], color="pale", barb_px=6)
        hair_mass(d, [(206, -282), (158, -286), (166, -230), (206, -242)], color="pale", barb_px=6)
        C = d.fill(crown, "blue.shade")
        with d.clipped(C):
            d.poly([(40, -460 + lift), (220, -460 + lift), (220, -280 + lift), (90, -280 + lift)], "blue")
        d.contour(crown, w=4.6, strokes=2)
        d.fill(brim, "ink", jitter=0.5)
        b = ellipse(FX + 2, -350 + lift + tilt * 0.5, 22, 20, 14)
        medallions(d, b, "gold", size=18, spacing=200)
        d.ink(b, w=2.6, closed=True)


ORMOND.part("head", parent="collar", at=(0, -24), z=10, tags=["face"],
            variants=["neutral", "blink", "smug", "smug+look_r", "joy", "anger", "shock", "shock+look_l"])(_ormond_head)
ORMOND.face = (FX + 10, -190)  # between the eyes and the moustache, for aiming close-ups


def _ormond_arm(lit):
    def fn(d, v):
        sleeve = [(-58, -24), (58, -24), (66, 120), (54, 262), (-50, 266), (-64, 120)]
        P = d.fill(sleeve, "blue" if lit else "blue.shade")
        with d.clipped(P):
            d.poly([(-80, -40), (-20, -40), (-34, 300), (-80, 300)], "blue.shade")
        dash_rows(d, sleeve, row=11, dash=6, gap=5, angle=80, w=1.6, opacity=0.8)
        d.contour(sleeve, w=4.5, strokes=2)
        cuff = [(-54, 232), (56, 228), (58, 270), (-52, 274)]
        d.fill(cuff, "gold", jitter=0.5)
        d.ink(cuff + [cuff[0]], w=3.2, taper=(0.03, 0.03))
    return fn


ORMOND.part("arm_l", parent="body", at=(-212, -520), z=6, side=-1)(_ormond_arm(False))
ORMOND.part("arm_r", parent="body", at=(212, -520), z=6, side=1)(_ormond_arm(True))


def _ormond_hand(lit, mirror):
    def fn(d, v):
        a = hand(d, 0, 0, angle=180, size=84, pose=v if v != "default" else "relaxed", lit=lit, view="back", mirror=mirror,
                 ring=(2, "gold") if lit else None)
        d.anchors.update({"pinch": a["pinch"], "grip": a["grip"]})
    return fn


ORMOND.part("hand_l", parent="arm_l", at=(0, 262), z=7, tags=["hand"], variants=["relaxed", "open", "fist", "pinch"])(_ormond_hand(False, False))
ORMOND.part("hand_r", parent="arm_r", at=(0, 262), z=7, tags=["hand"], variants=["relaxed", "open", "fist", "pinch"])(_ormond_hand(True, True))


# ======================================================================== Mags, the fishwife (thin, reacting)
MAGS = Char("mags", PAL, lead=False, height=930)
MX = -16  # her features sit toward screen left, toward Ormond


@MAGS.part("body", z=0)
def mags_body(d, v):
    with d.part("dress"):
        dress = [(-92, -560), (92, -560), (120, -300), (150, -20), (-150, -20), (-118, -300)]
        P = d.fill(dress, "blue")
        with d.clipped(P):
            d.poly([(-200, -600), (-70, -600), (-110, 0), (-200, 0)], "blue.shade")
        d.contour(dress, w=4.4, strokes=2)
        apron = [(-70, -430), (78, -430), (104, -60), (-96, -60)]
        A = d.fill(apron, "pale")
        florals(d, A, "skin", "gold", size=16, spacing=54)
        d.contour(apron, w=3.8, strokes=2)
        for s in (-1, 1):
            shoe = [(s * 20, -26), (s * 96, -28), (s * 118, 0), (s * 10, 2)]
            d.fill(shoe, "ink")
    with d.part("shawl"):
        shawl = [(-118, -590), (118, -590), (132, -470), (40, -380), (-40, -380), (-132, -470)]
        S = d.fill(shawl, "gold")
        plaid(d, S, "blue.shade", "skin", spacing=30, band=6, angle=30)
        d.contour(shawl, w=4.2, strokes=2)
        ticks(d, [(-60, -392), (60, -392), (40, -372), (-40, -372)], spacing=9, angle=95, length=8, w=1.7)


def _mags_head(d, v):
    expr, mods = parse_variant(v)
    shock = expr == "shock"
    drop = {"shock": 64, "anger": 10}.get(expr, 0)
    mx, my = MX - 6, -96
    jaw = jaw_drop(mx, my + 6, drop, 90)
    skull = [(0, 0), (58, -20), (96, -90), (112, -200), (100, -300), (52, -350), (-30, -352), (-92, -306), (-112, -200), (-100, -92), (-60, -20)]
    with d.part("skull"):
        with d.warped(jaw):
            P = d.fill(skull, "skin")
            with d.clipped(P):
                d.poly([(-160, -400), (-70, -400), (-86, -220), (-70, -80), (-40, 30), (-160, 30)], "skin.shade")
                d.fill(ellipse(66, -150, 22, 32, 12), "skin.light", jitter=0.4)
            d.contour(skull, w=4.6, strokes=3)
            fold(d, [(MX - 58, -150), (MX - 70, -104), (MX - 56, -62)], w=2.8)
            fold(d, [(MX + 52, -146), (MX + 62, -100), (MX + 48, -60)], w=2.8)
            pores(d, -50, -120, 18, 14, n=4)
    for s in (-1, 1):
        eye(d, MX + s * 30, -196, 25, v, side=s, skin="skin" if s > 0 else "skin.shade", bags=2)
        brow(d, MX + s * 32, -230 - (14 if shock else 0), 40, v, side=s, color="ink", thick=0.18)
    nose(d, MX - 8, -200, 116, 58, "long", side=-1)
    with d.warped(jaw):
        mouth(d, mx, my, 62 if not shock else 70, v if expr in ("shock", "anger", "fear", "grief") else "neutral", gold=())
    with d.part("scarf"):
        top = [(-128, -230), (-120, -340), (-40, -398), (52, -398), (124, -340), (132, -230), (100, -232), (84, -316), (0, -352), (-86, -316), (-100, -228)]
        S = d.fill(top, "gold")
        plaid(d, S, "blue.shade", "skin", spacing=28, band=6, angle=-20)
        d.contour(top, w=4.2, strokes=3)
        with d.warped(jaw):
            knot = [(-30, 0), (30, -6), (44, 36), (0, 58), (-40, 36)]
            d.fill(knot, "gold")
            d.contour(knot, w=3.8, strokes=2)
        hair_mass(d, [(-84, -312), (-30, -340), (-24, -300), (-70, -282)], color="pale", barb_px=5)


MAGS.part("head", parent="body", at=(0, -578), z=10, tags=["face"], variants=["neutral", "blink", "shock", "shock+look_r", "anger", "neutral+look_l"])(_mags_head)
MAGS.face = (MX - 4, -170)


def _mags_arm(lit):
    def fn(d, v):
        sleeve = [(-30, -16), (30, -16), (34, 130), (26, 250), (-24, 252), (-34, 130)]
        d.fill(sleeve, "blue" if lit else "blue.shade")
        d.contour(sleeve, w=4.0, strokes=2)
    return fn


MAGS.part("arm_l", parent="body", at=(-104, -548), z=6, side=-1)(_mags_arm(False))
MAGS.part("arm_r", parent="body", at=(104, -548), z=6, side=1)(_mags_arm(True))


def _mags_hand(lit, mirror):
    def fn(d, v):
        a = hand(d, 0, 0, angle=180, size=56, pose=v if v != "default" else "hold", lit=lit, view="back", mirror=mirror)
        d.anchors.update({"pinch": a["pinch"], "grip": a["grip"]})
    return fn


MAGS.part("hand_l", parent="arm_l", at=(0, 248), z=7, tags=["hand"], variants=["hold", "open", "fist"])(_mags_hand(False, False))
MAGS.part("hand_r", parent="arm_r", at=(0, 248), z=7, tags=["hand"], variants=["hold", "open", "fist"])(_mags_hand(True, True))


# ======================================================================== props (every noun gets a drawing)
def coin(d):
    with d.part("coin"):
        c = ellipse(0, 0, 30, 30, 26)
        d.fill(c, "gold", jitter=0.3)
        d.fill(ellipse(-6, -6, 18, 18, 16), "gold.light", jitter=0.3)
        d.contour(c, w=3.6, strokes=2)
        d.ink(ellipse(0, 0, 21, 21, 20), w=1.8, closed=True)
        d.ink([(-8, 6), (-5, -6), (0, 2), (5, -6), (8, 6)], w=2.2, taper=(0.1, 0.1))
        glint(d, 16, -14, 15)


def fish(d):
    with d.part("fish"):
        body = [(0, -10), (40, -30), (120, -26), (170, -6), (120, 14), (40, 16)]
        B = d.fill(body, "pale")
        with d.clipped(B):
            d.poly([(0, 2), (180, 2), (180, 40), (0, 40)], "fog")
        ticks(d, B, spacing=9, angle=90, length=5, w=1.4, cluster=(1, 1))
        d.contour(body, w=3.4, strokes=2)
        tail = [(0, -10), (-34, -36), (-22, -6), (-34, 22)]
        d.fill(tail, "fog")
        d.contour(tail, w=3.0, strokes=1)
        d.dot(146, -8, rad=2.6)
