# Animation principles

Camera, transitions, parallax, acting, face timing and background life. Every number here is what the kit does by default, so any other pipeline can match it.

Contents: 1 Camera, 2 Whips, 3 Parallax, 4 Acting, 5 Cues on words, 6 Face cadence, 7 Something new every second, 8 Motion share, 9 Determinism, 10 What goes wrong.

## 1. Camera

The camera is never still: push-ins, drifts, orbits around a set, punch-ins on reveals.

| Move | What it does | Starting numbers | Kit |
|---|---|---|---|
| push | zooms in on a subject | 10 to 20 percent over the shot (1.55 to 1.78) | `Cam.push(x, y, z0, z1)` |
| pull | zooms out to reveal | 1.2 to 1.05 | `Cam.pull(x, y, z0, z1)` |
| drift | pans across or down a set | 100 to 250 units | `Cam.drift(x0, y0, x1, y1, zoom, z1=None)` |
| orbit | slides sideways around the subject so the layers slide past each other | 140 to 150 units, 1.6 degrees of roll | `Cam.orbit(x, y, zoom, side, amount, rot)` |
| punch-in | drifts, then snaps in on a reveal word | times 1.2 to 1.35, snapped with a 12 percent overshoot at 3 Hz | `Cam.punch_in(x, y, z0, z1, at="w:coin")` |

1. Every shot has a move. On top of it, every camera creeps on its own (10 units of drift and 1.2 percent of zoom across the shot), so no frame is ever locked off.
2. Moves ease in and out. Only punch-ins snap.
3. Aim close-ups at the face, not at the body: `Cam.push(*hero.aim("smug", "joy", zoom=1.55), 1.55, 1.78)`. `aim` puts the face 38 percent of the way down the frame, above the caption band. Give it both acts when the pose changes inside the shot, so the face stays framed in both.
4. Pull wider whenever the body is acting. Tight close-ups hide hands and raised arms.
5. The camera never shows past the edge of a set (set-and-lighting.md section 7).

## 2. Whips

No hard cuts. Every change of shot is a whip of 4 to 6 frames.

1. **Blur-whip** between two shots in the same location: the frame smears sideways along a fast pan.
2. **Zoom-whip** between locations: a fast zoom through the frame.
3. The kit uses 2 frames at the end of the outgoing shot and 3 at the start of the incoming one: 5 frames.
4. The whip frames sit inside the shot files, so the shots join with a plain stream copy.
5. Each whip frame is a real motion blur: the kit averages 12 subframes across the frame's exposure, then smears them along the move (a box blur along the pan for a blur-whip, a 1.6 px gaussian for a zoom-whip). It reads as one streak. Discrete copies of the frame read as a strobe and are wrong.
6. Each whip gets a whoosh (captions-and-sound.md section 4).

## 3. Parallax

1. Per frame, pose the joints, multiply by the camera matrix, and draw each layer straight to the output size with one affine transform. Never resample a layer twice.
2. For a layer at depth d and a camera at (x, y) with zoom z and roll r, the affine from layer units to output pixels is:

```
translate(W/2, H/2) · rotate(r) · scale(z^d · S/1080) · translate(-x·d, -y·d)
```

   where S is the frame's short side. Depth 1 is the action layer. Smaller depths move less (far), larger depths move more (front).
3. With a home view (`Set(home=(hx, hy, hz))`), layers are drawn as seen from home, and each depth first gets `k = hz^(1-d)` then `translate(hx·(d-k), hy·(d-k)) · scale(k)`, so all layers line up at the home camera.

## 4. Acting

Pose changes snap in one frame and overshoot on a spring.

The snap, for every joint channel (angle, offset, scale, arm swing), with t in seconds since the cue:

```
value(t) = new + (new - old) · 0.2 · e^(-t / 0.11) · cos(2π · 3.2 · t)
```

At t = 0 the pose is already 20 percent past its target. It rings back and settles in about 0.3 s. A slow change (grief) glides over 1.2 s with a smoothstep and no overshoot.

The presets (kit `ACTS`), with the source's body language:

| Act | Source | Head | Body | Arms and hands | Breathing |
|---|---|---|---|---|---|
| calm | slow breathing and a blink | neutral | still | hanging | 1.2 percent at 0.28 Hz |
| talk | | neutral+talk, tilted 2 degrees | | | 1.4 percent at 0.35 Hz |
| smug | chin up, head cocked, a silent chuckle | smug, cocked -9 degrees, up 8 | leaning back 2 degrees | | chuckle bob 4 px |
| joy | | joy, tilted -5 degrees, up 10 | stretches 2 percent taller | swung out 35, hands open | 2 percent at 0.9 Hz, chuckle bob 6 px |
| shock | head back, body recoiling, hands flying off what they hold | shock, thrown back -12 degrees, up 16 | recoils 26 units, tilts -6 degrees | flung out 62, hands open; held props fly off | 2.2 percent at 1.6 Hz |
| fear | | fear, ducked 8, tilted 6 | shrinks 2 percent, leans away | out 20, hands open | 2 percent at 1.8 Hz |
| anger | a fist up, head forward, chest heaving | anger, forward 14, tilted 6 | leans in 8 | one arm up at 150 with an "up" arm drawing, both fists | chest heaving 4 percent at 1.1 Hz |
| grief | head down, shoulders dropping, slow | grief, down 12, bowed 16 degrees | shoulders drop 16, sags 1.5 percent | hanging | 1 percent at 0.18 Hz, glide instead of snap |

1. A cue switches the whole pose at once; parts without a target return to rest on the same spring.
2. A one-off pose for one story is a dict: `{"arm_r": {"out": 138}, "hand_r": {"variant": "pinch"}, "head": {"variant": "smug"}}`.
3. Leave at least 0.3 s between cues on one actor so each snap is seen settling.
4. Every pose that changes the silhouette needs its own drawn part (character-design.md section 8).

## 5. Cues on words

Hang every shot, action and caption on the word times.

1. Times inside a shot are seconds from the shot's start, or a word: `"w:coin"` is the moment "coin" starts inside this shot; `"w12"` is word 12 of the whole script.
2. Put reactions on the word that causes them: Mags goes into shock on "gone", the camera punches in on "coin", the fog starts on "fog".
3. `Shot(words=(first, last))` gives each shot its words; the shot lasts as long as they are spoken (or shown, with no voice).

## 6. Face cadence

Faces change every 0.3 to 0.8 s while a character is on screen.

1. A change is any new head drawing: a new expression, a blink, a glance (`+look_l`, `+look_r`, `+look_down`), a talk flap (`+talk`).
2. The kit fills the time between cues on its own (`Actor(cadence=True)`):
   - the first change comes 0.45 to 0.75 s after a cue;
   - a blink lasts 0.1 s (3 frames);
   - a glance or talk flap lasts 0.35 to 0.6 s;
   - changes are 0.35 to 0.7 s apart;
   - nothing runs into the next cue: a glance is shortened, swapped for a blink, or skipped.
3. Shock and fear do not blink. Draw `+look_l` and `+look_r` variants of any shock head that is held, or the face will freeze.
4. The audit reports the longest hold. Over 0.9 s, it names the drawing and the variant to add.

## 7. Something new every second

Something new starts about every second. Count these as new:

1. a pose snap or a face change;
2. a prop popping in or flying off;
3. a camera punch-in or a whip;
4. a new caption chunk;
5. a background event: a bird crossing, fog arriving, a door swinging, a sign starting to sway.

Plan at least one per second of each shot in the shot list. The caption chunks alone (about 1.1 s each) nearly meet it; add a pose or face change in every shot as well.

## 8. Motion share

Something moves in at least 95 percent of frames. The renderer measures the change between neighbouring frames and stores it in `report.json`; `cel.py audit` reports the share. The camera creep, breathing, face cadence and background life together keep it at or near 100 percent. Below 95 percent, a shot is frozen: find it and add life or a camera move.

## 9. Determinism

1. Use a fixed random seed, reseeded at the start of every body part, so each part redraws identically on every frame and only what you change moves.
2. The kit derives each part's seed from the story seed plus the part's names (`d.part("skull")`), so adding a new part never changes the old ones.
3. If the whole drawing shimmers between expressions, a part is not being reseeded: something is drawn outside `d.part`, or randomness comes from somewhere other than `d.r()`.
4. Rendering twice gives byte-identical frames.

## 10. What goes wrong

| Problem | Fix |
|---|---|
| A frame feels like a still | Add a camera move, a life element, or a face change |
| A pose eases in like a slideshow | Use the snap: the jump happens in one frame |
| A pose change cannot be read | It does not change the silhouette; push it or draw a new part |
| Hands and arms out of frame while acting | Pull wider (MEDIUM or WIDE) |
| A whip looks like a stutter of copies | Blur across the exposure (section 2.5) |
| A hard cut | Every shot after the first needs a whip in |
| A face frozen on shock | Draw `shock+look_l` and `shock+look_r` |
| Everything shimmers | A part is not reseeded (section 9) |
