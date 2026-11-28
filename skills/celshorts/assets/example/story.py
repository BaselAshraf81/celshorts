"""The Bell Seller: an invented 11-second test scene, captions only. Reference for the API.

    python ../../scripts/cel.py timing story.py     word times, shot lengths, pace
    python ../../scripts/cel.py design story.py     stage 2 design sheet
    python ../../scripts/cel.py stills story.py     stage 3 stills and contact sheet
    python ../../scripts/cel.py render story.py     stage 5 and 6
    python ../../scripts/cel.py audit story.py      stage 7

Shot list (clause: subject, expression, body action, camera move):
 1 WIDE      The town bell is gone.     Empty belfry, rope swinging; Mags shocked, drops her fish; Ormond smug. Drift down the tower.
 2 CU        The watchman is smiling.   Ormond smug, grin widens on "smiling", silent chuckle. Push in.
 3 INSERT    He sold it for one coin.   His ringed hand snaps up holding the coin. Punch in on "coin".
 4 REACTION  Now fog rolls in.          Mags glaring at him; fog rolls in behind her and she goes white. Orbit left.
 5 WIDE      His son's ship             The quay, fog on the water, one lantern far out. Push toward it.
 6 CU        is out there.              Ormond smug with the coin by his face; jaw drops, coin flies. Punch in on "out".
"""
from cast import MAGS, ORMOND, coin, fish
from sets import QUAY, SET_VIEWS, STREET
from world import PAL, SCRIPT

from celkit import Actor, Cam, Prop, Shot, Story

ORM_X, MAG_X = -170, 300

# A one-off pose for this story: right arm up, pinching the coin beside his face, still smug.
COIN_UP = {"head": {"variant": "smug", "angle": -9, "dy": -8}, "body": {"angle": -2}, "arm_r": {"out": 138},
           "hand_r": {"variant": "pinch"}, "chuckle": 4.0, "breath": (0.012, 0.3)}


def ormond(*cues, start="calm"):
    return Actor(ORMOND, ORM_X, 0, cues=list(cues), start=start, z=10)


def mags(*cues, start="calm"):
    return Actor(MAGS, MAG_X, 0, cues=list(cues), start=start, z=5)


def held(name, fn, who, hand="hand_r", anchor="pinch", offset=(0, 0), z=20):
    return Prop(name, fn, x=offset[0], y=offset[1], z=z, on=(who, hand, anchor), appear=None, drop=True)


# The coin sits behind the hand (z 6.5 is between the arm at 6 and the hand at 7), nudged out past the
# index fingertip, so the finger grips its edge instead of the coin floating on top of the fist.
def coin_held():
    return held("coin", coin, "ormond", offset=(-20, 36), z=6.5)


# Aim each close-up between the face positions of the poses it moves through.
o_cu = ormond(start="smug")
o_coin = ormond(start=COIN_UP)
hx, hy = o_coin.where("hand_r", COIN_UP, (0, 60))
m_cu = mags(start="anger")

SHOTS = [
    Shot("bell", STREET, "WIDE", Cam.drift(60, -1010, 0, -900, zoom=0.86, z1=0.9),
         actors=[ormond(start="smug"), mags(("w:gone", "shock"))],
         props=[held("fish", fish, "mags", anchor="grip")], words=(0, 4),
         note="Empty belfry, rope swinging; Mags shocked, drops her fish; Ormond smug. Drift down the tower."),
    Shot("smile", STREET, "CU", Cam.push(*o_cu.aim("smug", "joy", zoom=1.55), 1.55, 1.78),
         actors=[ormond(("w:smiling", "joy"), start="smug")], words=(5, 8),
         note="Ormond smug, grin widens on 'smiling', silent chuckle. Push in."),
    Shot("coin", STREET, "INSERT", Cam.punch_in(hx, hy, z0=3.4, z1=4.2, at="w:coin"),
         actors=[ormond((0.25, COIN_UP), start="smug")], props=[coin_held()], words=(9, 14),
         note="His ringed hand snaps up into frame holding the coin. Punch in on 'coin'."),
    Shot("fog", STREET, "REACTION", Cam.orbit(*m_cu.aim("anger", "shock", zoom=1.6), zoom=1.6, side=-1, amount=150),
         actors=[mags(("w:fog", "shock"), start="anger")], words=(15, 18),
         note="Mags glaring at him; fog rolls in behind her and she goes white. Orbit left."),
    Shot("ship", QUAY, "WIDE", Cam.push(-60, -760, 0.92, 1.08), words=(19, 21),
         note="The quay, fog on the water, one lantern far out. Push toward it."),
    Shot("realise", STREET, "CU", Cam.punch_in(*o_coin.aim(COIN_UP, "shock", zoom=1.5), z0=1.5, z1=1.85, at="w:out"),
         actors=[ormond(("w:out", "shock"), start=COIN_UP)], props=[coin_held()], words=(22, 24),
         note="Ormond smug with the coin by his face; jaw drops, the coin flies. Punch in on 'out'."),
]

STORY = Story("The Bell Seller", PAL, SCRIPT, SHOTS, synth_sfx=True)
CAST = [ORMOND, MAGS]
