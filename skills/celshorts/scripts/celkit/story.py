"""celkit story: what a story file declares. One Story holds the palette, script, sets, cast and shots.

Times inside a shot are seconds from the shot's start, or a word: "w:coin" is the moment the word
"coin" starts inside this shot, "w12" is word 12 of the whole script.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Actor:
    char: object
    x: float
    y: float
    scale: float = 1.0
    flip: bool = False
    cues: list = field(default_factory=list)  # [(time, act)] act = preset name or {part: {...}}
    z: int = 0
    depth: float = 1.0
    start: str = "calm"
    cadence: bool = True  # insert blinks and glances so the face changes every 0.3 to 0.8 s

    def face(self, act=None):
        """Set coordinates of the middle of the face (Char.face, in head coordinates) in pose `act`."""
        return self.where("head", act, getattr(self.char, "face", (0.0, -0.18 * self.char.height)))

    def aim(self, *acts, zoom=1.6, eyes=0.38, size=(1080, 1920)):
        """Camera centre for a close-up at `zoom` that puts the face `eyes` of the way down the frame.
        Give two acts when the pose changes in the shot: the face is framed between both positions.
            Cam.push(*hero.aim("smug", zoom=1.6), 1.6, 1.8)"""
        pts = [self.face(a) for a in (acts or (None,))]
        x = sum(p[0] for p in pts) / len(pts)
        y = sum(p[1] for p in pts) / len(pts)
        frame_h = size[1] / (zoom * min(size) / 1080.0)
        return x, y + (0.5 - eyes) * frame_h

    def where(self, part: str, act=None, point=(0.0, 0.0)):
        """Set coordinates of a point in one of this actor's parts, posed by `act` (settled, no spring).
        Use it to aim cameras: Cam.push(*hero.where("head", "smug", (0, -200)), 1.9, 2.0)."""
        from .core import apply, chain, scale, translate
        from .rig import DEFAULT, world_transforms
        spec = (self.char.acts.get(act, {}) if isinstance(act, str) else act) or {}
        pose = {}
        for name in self.char.parts:
            j = dict(DEFAULT)
            j.update({k: v for k, v in spec.get(name, {}).items() if k != "variant"})
            pose[name] = j
        root = chain(translate(self.x, self.y), scale(-self.scale if self.flip else self.scale, self.scale))
        return apply(world_transforms(self.char, pose, root)[part], [point])[0]


@dataclass
class Prop:
    name: str
    fn: object                # fn(d): draw the prop with its handle at (0, 0)
    x: float = 0.0            # where it lies; when held, the offset from the anchor in the hand's frame
    y: float = 0.0
    z: float = 20             # when held, a z under the hand part's z tucks it behind the fingers
    depth: float = 1.0
    scale: float = 1.0
    on: tuple | None = None   # (actor char name, part, anchor) to hold it, e.g. ("watch", "hand_r", "pinch")
    appear: object = 0.0      # time it pops in (spring); None = present from the start
    drop: bool = True         # flies off when the holder acts shocked
    spin: float = 0.0         # degrees per second while held or lying


@dataclass
class Shot:
    name: str
    set: object
    framing: str              # CU, WIDE, INSERT, REACTION, MEDIUM
    cam: object
    actors: list = field(default_factory=list)
    props: list = field(default_factory=list)
    words: tuple | None = None  # (first, last) word index this shot covers
    seconds: float | None = None  # length when there are no words to hang on
    defocus: float | None = None  # px of set blur; None = by framing
    whip: str | None = None   # incoming whip: 'blur' or 'zoom'; None = by location
    sfx: list = field(default_factory=list)  # [(time, kind)]
    note: str = ""            # who/what, expression, body action, camera move (the shot list line)


DEFOCUS = {"CU": 9.0, "INSERT": 11.0, "REACTION": 7.0, "MEDIUM": 0.0, "WIDE": 0.0}


@dataclass
class Story:
    title: str
    palette: object
    script: str
    shots: list
    size: tuple = (1080, 1920)
    fps: int = 30
    seed: int = 7
    voice: str | None = None       # the voiceover, relative to the story folder; word times come from
                                   # voice.words.json next to it, else Whisper, else spread by length
    sfx_pack: str | None = None    # folder of sound effects, sorted into kinds by file name
    synth_sfx: bool = True         # synthesise plain effects for every event nothing else covers
    music: str | None = None       # optional music bed, relative to the story folder
    music_db: float = -18.0        # music level against the voice's loud parts (ducked further while it talks)
    captions: bool = True
    upper_captions: bool = False
    out: str = "build"
    finish: dict = field(default_factory=dict)
