"""Cast: every character and every prop drawing (Stage 2). REPLACE the placeholders: they show the
structure the kit needs, not a design. Copy patterns from {{SCRIPTS}}/../assets/example/cast.py, never
its characters. Rules: character-design.md, style-bible.md sections 4 and 5."""
from world import PAL
from celkit import (Char, brow, dash_rows, ear, ellipse, eye, fold, hair_mass, hand, jaw_drop, mouth, nose, parse_variant, plaid, pores,
                    stubble)


def _hand(size, lit, mirror, ring=None, default="relaxed"):
    """Two separate hands per character: one lit, one in shade. Anchors let props hang on them."""
    def fn(d, v):
        a = hand(d, 0, 0, angle=180, size=size, pose=v if v != "default" else default, lit=lit, view="back", mirror=mirror, ring=ring)
        d.anchors.update({"pinch": a["pinch"], "grip": a["grip"]})
    return fn


# ======================================================================== the lead: REPLACE (huge build here)
LEAD = Char("lead", PAL, lead=True, height=1000)
FX = 16  # the features sit toward the side the lead faces (screen right)


@LEAD.part("body", z=0)
def lead_body(d, v):
    with d.part("legs"):
        for s in (-1, 1):
            leg = [(s * 26, -240), (s * 112, -240), (s * 106, -44), (s * 36, -44)]
            d.fill(leg, "blue.shade")
            d.contour(leg, w=4.2, strokes=2)
            d.fill([(s * 18, -56), (s * 126, -60), (s * 150, -16), (s * 142, 4), (s * 12, 4)], "ink")
    with d.part("coat"):
        coat = [(-196, -560), (-64, -592), (64, -592), (196, -560), (244, -320), (258, -150), (0, -138), (-258, -150), (-244, -320)]
        P = d.fill(coat, "blue")
        with d.clipped(P):
            d.poly([(-320, -640), (-118, -640), (-166, -100), (-320, -100)], "blue.shade")
        dash_rows(d, coat, row=12, dash=7, gap=6, angle=-6, w=1.7, opacity=0.8)
        d.contour(coat, w=4.8, strokes=3)
        d.ink([(10, -584), (0, -330), (14, -142)], w=3.2)
        for k in range(3):
            b = ellipse(44, -520 + k * 120, 14, 14, 14)
            d.fill(b, "gold")
            d.ink(b, w=2.6, closed=True)


@LEAD.part("collar", parent="body", at=(0, -572), z=5)
def lead_collar(d, v):
    with d.part("neck"):
        d.fill([(-92, -40), (92, -40), (100, 24), (-100, 24)], "skin.shade")
    with d.part("lapels"):
        for s in (-1, 1):
            lap = [(s * 24, 30), (s * 172, -8), (s * 194, -86), (s * 134, -56), (s * 60, -16)]
            d.fill(lap, "blue.shade" if s < 0 else "blue")
            d.contour(lap, w=4.2, strokes=2)


def lead_head(d, v):
    expr, mods = parse_variant(v)
    shock = expr == "shock"
    drop = {"shock": 84, "anger": 14, "joy": 18, "smug": 8}.get(expr, 0)  # the jaw really drops
    mx, my = FX + 8, -112
    jaw = jaw_drop(mx, my + 8, drop, 160)
    skull = [(0, 0), (104, -14), (164, -64), (186, -150), (172, -236), (122, -300), (34, -326), (-58, -318), (-142, -284), (-180, -214),
             (-188, -136), (-162, -58), (-104, -14)]
    with d.part("skull"):
        with d.warped(jaw):
            P = d.fill(skull, "skin")
            with d.clipped(P):
                d.poly([(-230, -360), (-112, -360), (-140, -220), (-128, -110), (-88, -36), (-56, 40), (-230, 40)], "skin.shade")
                d.fill(ellipse(118, -146, 36, 22, 14, rot=-20), "skin.light", jitter=0.5)
            d.contour(skull, w=4.8, strokes=3)
            fold(d, [(-78, -160), (-96, -102), (-80, -46)], w=3.2)
            fold(d, [(FX + 100, -158), (FX + 118, -98), (FX + 98, -44)], w=3.2)
            stubble(d, [(-110, -90), (FX + 140, -90), (FX + 120, -36), (FX, -14), (-96, -30)], spacing=8)
            pores(d, 118, -132, 26, 16, n=6)
    ear(d, -184, -170, 66, side=-1, skin="skin.shade")
    ear(d, 186, -170, 66, side=1)
    for s in (-1, 1):
        eye(d, FX + s * 36, -200, 30, v, side=s, skin="skin" if s > 0 else "skin.shade", bags=2)
        brow(d, FX + s * 40, -242 - (18 if shock else 0), 56, v, side=s, color="ink", thick=0.24)
    nose(d, FX, -204, 100, 90 if expr != "anger" else 104, "bulb", side=1)
    mv = {"smug": "joy", "joy": "joy", "blink": "neutral"}.get(expr, expr)
    with d.warped(jaw):
        mouth(d, mx, my, 140 if expr in ("smug", "joy") else 112, mv, open={"smug": 0.16, "joy": 0.3}.get(expr),
              smile=0.75 if expr in ("smug", "joy") else None)
    with d.part("hair"):
        hair_mass(d, [(-178, -238), (-150, -292), (-60, -336), (60, -340), (150, -294), (178, -238), (128, -266), (40, -294), (-60, -296),
                      (-140, -264)], color="ink", barb_px=6)


LEAD.part("head", parent="collar", at=(0, -24), z=10, tags=["face"],
          variants=["neutral", "blink", "smug", "smug+look_r", "joy", "anger", "shock", "shock+look_l"])(lead_head)
LEAD.face = (FX + 8, -180)  # middle of the face in head coordinates, for aiming close-ups


def _lead_arm(lit):
    def fn(d, v):
        if v == "up":  # REPLACE: a raised arm changes the outline, so it is its own drawing (bent at the elbow)
            sleeve = [(-50, -20), (50, -20), (72, 110), (44, 250), (-44, 256), (-36, 118)]
        else:
            sleeve = [(-50, -20), (50, -20), (58, 120), (48, 250), (-44, 254), (-56, 120)]
        d.fill(sleeve, "blue" if lit else "blue.shade")
        dash_rows(d, sleeve, row=11, dash=6, gap=5, angle=80, w=1.6, opacity=0.8)
        d.contour(sleeve, w=4.4, strokes=2)
        cuff = [(-48, 222), (50, 218), (52, 258), (-46, 262)]
        d.fill(cuff, "blue.light", jitter=0.5)
        d.ink(cuff + [cuff[0]], w=3.0, taper=(0.03, 0.03))
    return fn


LEAD.part("arm_l", parent="body", at=(-200, -520), z=6, side=-1, variants=["default", "up"])(_lead_arm(False))
LEAD.part("arm_r", parent="body", at=(200, -520), z=6, side=1, variants=["default", "up"])(_lead_arm(True))
HANDS = ["relaxed", "open", "fist", "pinch", "point"]
LEAD.part("hand_l", parent="arm_l", at=(0, 250), z=7, tags=["hand"], variants=HANDS)(_hand(76, False, False))
LEAD.part("hand_r", parent="arm_r", at=(0, 250), z=7, tags=["hand"], variants=HANDS)(_hand(76, True, True, ring=(2, "gold")))


# ======================================================================== the reactor: REPLACE (thin build here)
REACTOR = Char("reactor", PAL, lead=False, height=960)
RX = -14  # features toward screen left, toward the lead


@REACTOR.part("body", z=0)
def reactor_body(d, v):
    with d.part("robe"):
        robe = [(-80, -600), (80, -600), (100, -320), (128, -20), (-128, -20), (-100, -320)]
        P = d.fill(robe, "blue.shade")
        with d.clipped(P):
            d.poly([(30, -640), (200, -640), (200, 0), (60, 0)], "blue")
        d.contour(robe, w=4.4, strokes=2)
        sash = [(-96, -330), (96, -330), (100, -290), (-100, -290)]
        S = d.fill(sash, "gold")
        plaid(d, S, "blue.shade", "skin", spacing=26, band=6, angle=20)
        d.contour(sash, w=3.6, strokes=2)
        for s in (-1, 1):
            d.fill([(s * 16, -24), (s * 86, -26), (s * 104, 0), (s * 8, 2)], "ink")


def reactor_head(d, v):
    expr, mods = parse_variant(v)
    shock = expr == "shock"
    drop = {"shock": 60, "anger": 10}.get(expr, 0)
    mx, my = RX - 4, -92
    jaw = jaw_drop(mx, my + 6, drop, 86)
    skull = [(0, 0), (54, -22), (88, -96), (100, -210), (84, -312), (36, -356), (-34, -354), (-84, -310), (-100, -206), (-90, -96), (-54, -22)]
    with d.part("skull"):
        with d.warped(jaw):
            P = d.fill(skull, "skin")
            with d.clipped(P):
                d.poly([(-150, -400), (-62, -400), (-78, -220), (-62, -80), (-34, 30), (-150, 30)], "skin.shade")
                d.fill(ellipse(58, -150, 18, 30, 12), "skin.light", jitter=0.4)
            d.contour(skull, w=4.6, strokes=3)
            fold(d, [(RX - 52, -150), (RX - 64, -104), (RX - 50, -62)], w=2.8)
            fold(d, [(RX + 48, -146), (RX + 58, -100), (RX + 44, -60)], w=2.8)
    for s in (-1, 1):
        eye(d, RX + s * 28, -200, 24, v, side=s, skin="skin" if s > 0 else "skin.shade", bags=1)
        brow(d, RX + s * 30, -232 - (14 if shock else 0), 38, v, side=s, color="ink", thick=0.2)
    nose(d, RX - 6, -204, 120, 52, "long", side=-1)
    with d.warped(jaw):
        mouth(d, mx, my, 58 if not shock else 66, v if expr in ("shock", "anger", "fear", "grief") else "neutral")
    with d.part("hair"):
        hair_mass(d, [(-96, -300), (-40, -372), (40, -376), (96, -304), (60, -330), (0, -346), (-60, -330)], color="pale", barb_px=5)


REACTOR.part("head", parent="body", at=(0, -610), z=10, tags=["face"],
             variants=["neutral", "blink", "shock", "shock+look_r", "anger", "neutral+look_l"])(reactor_head)
REACTOR.face = (RX - 4, -170)


def _reactor_arm(lit):
    def fn(d, v):
        sleeve = [(-30, -16), (30, -16), (34, 130), (26, 250), (-24, 252), (-34, 130)]
        d.fill(sleeve, "blue" if lit else "blue.shade")
        d.contour(sleeve, w=4.0, strokes=2)
    return fn


REACTOR.part("arm_l", parent="body", at=(-96, -580), z=6, side=-1)(_reactor_arm(False))
REACTOR.part("arm_r", parent="body", at=(96, -580), z=6, side=1)(_reactor_arm(True))
REACTOR.part("hand_l", parent="arm_l", at=(0, 248), z=7, tags=["hand"], variants=["relaxed", "open", "fist"])(_hand(54, False, False))
REACTOR.part("hand_r", parent="arm_r", at=(0, 248), z=7, tags=["hand"], variants=["relaxed", "open", "fist"])(_hand(54, True, True))


# ======================================================================== props: every noun in the script gets a drawing
def letter(d):
    """REPLACE. A folded letter. The handle (where the fingers hold it) is at (0, 0) and the paper runs
    toward +y, which is the fingertip direction of a held prop. Ink squiggles, never readable words."""
    d.corner = 50  # paper keeps its corners; characters stay fully smooth
    with d.part("letter"):
        sheet = [(-30, -12), (44, -16), (40, 96), (-36, 100)]
        d.fill(sheet, "pale", jitter=0.4)
        with d.clipped(sheet):
            d.poly([(12, -30), (70, -30), (70, 120), (18, 120)], "pale.shade")
        for k in range(4):
            y = 14 + k * 18
            d.fine([(-22, y), (-8, y - 3), (6, y + 2), (26, y - 2)], w=1.4)
        d.contour(sheet, w=3.6, strokes=2)
