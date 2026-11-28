"""Story: the shots (Stage 3), STORY and CAST. REPLACE the placeholders.
    python {{SCRIPTS}}/cel.py timing story.py      word times, shot lengths, pace
    python {{SCRIPTS}}/cel.py design story.py      the design sheet
    python {{SCRIPTS}}/cel.py stills story.py      one still per shot and the contact sheet
    python {{SCRIPTS}}/cel.py render story.py --jobs 4
    python {{SCRIPTS}}/cel.py audit story.py
Every shot: who or what is on screen, an expression, a body action and a camera move (its note).
Cycle CU, WIDE, INSERT, REACTION; never the same framing twice in a row. Times are seconds from the
shot's start or words: "w:coin" is when "coin" starts inside this shot.
"""
from world import PAL, SCRIPT
from cast import LEAD, REACTOR, letter
from sets import SET_ONE, SET_VIEWS  # noqa: F401  (cel.py design reads SET_VIEWS from here)
from celkit import Actor, Cam, Prop, Shot, Story

LEAD_X, REACTOR_X = -170, 300


def lead(*cues, start="calm"):
    return Actor(LEAD, LEAD_X, 0, cues=list(cues), start=start, z=10)


def reactor(*cues, start="calm"):
    return Actor(REACTOR, REACTOR_X, 0, cues=list(cues), start=start, z=5)


# A one-off pose for this story: right arm up, pinching the letter, smug.
LETTER_UP = {"head": {"variant": "smug", "angle": -8, "dy": -8}, "arm_r": {"out": 130}, "hand_r": {"variant": "pinch"},
             "chuckle": 4.0, "breath": (0.012, 0.3)}

# Aim close-ups at the face, between the poses the shot moves through.
l_cu = lead(start="smug")
r_cu = reactor(start="anger")
hx, hy = lead(start=LETTER_UP).where("hand_r", LETTER_UP, (0, 60))

SHOTS = [
    Shot("one", SET_ONE, "WIDE", Cam.drift(40, -900, 0, -820, zoom=0.88, z1=0.92),
         actors=[lead(start="smug"), reactor((0.9, "shock"))], words=(0, 2),
         note="REPLACE: both in the set; the reactor jumps in shock; the lead smug. Drift down."),
    Shot("two", SET_ONE, "CU", Cam.push(*l_cu.aim("smug", "joy", zoom=1.55), 1.55, 1.75),
         actors=[lead((0.8, "joy"), start="smug")], words=(3, 6),
         note="REPLACE: the lead's grin widens. Push in."),
    Shot("three", SET_ONE, "INSERT", Cam.punch_in(hx, hy, z0=3.2, z1=3.9, at=0.45),
         actors=[lead((0.2, LETTER_UP), start="smug")],
         props=[Prop("letter", letter, x=-16, y=24, z=6.5, on=("lead", "hand_r", "pinch"), appear=None)], words=(7, 10),
         note="REPLACE: the hand snaps up holding the letter. Punch in."),
    Shot("four", SET_ONE, "REACTION", Cam.orbit(*r_cu.aim("anger", "shock", zoom=1.6), zoom=1.6, side=-1, amount=140),
         actors=[reactor((0.9, "shock"), start="anger")], words=(11, 14),
         note="REPLACE: the reactor glares, then goes white. Orbit left."),
]

STORY = Story("REPLACE title", PAL, SCRIPT, SHOTS)
CAST = [LEAD, REACTOR]
