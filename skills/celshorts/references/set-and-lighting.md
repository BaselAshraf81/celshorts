# Sets, light and props

How to build each location from the story, light it, keep it alive, and draw every prop. Line, colour and material marks are in style-bible.md.

Contents: 1 Sets from the story, 2 Depth layers, 3 Light, 4 The glint, 5 Focus, 6 Background life, 7 Bounds, 8 Props, 9 Worked examples, 10 Kit notes.

## 1. Sets from the story

1. Build each location the script names or implies: a throne room, a street, a farm, a ship, a courtroom, a market, a battlefield.
2. How many: 1 set for a 10 s test, 2 to 4 for 60 to 90 s, up to 5 for 120 s. A set must earn at least 2 shots; for a single beat, use an insert instead.
3. Build new sets for every story. Never reuse one, even repainted.
4. Write a set brief before drawing: location, era, light mode, sun angle, the layers and what is in each, the background life, the glint, the bounds.

## 2. Depth layers

Build each set in depth layers so the camera gets parallax when it moves.

| Layer | Depth | z | Holds | Marks |
|---|---|---|---|---|
| sky | 0.1 to 0.3 | -100 | sky tone, moon or sun, stars, clouds | almost none |
| far | 0.3 to 0.5 | -90 | distant roofs, hills, horizon, sea | sparse |
| back | 0.6 to 0.9 | -60 to -40 | building fronts, back walls, the tower | medium |
| action | 1.0 | -20 | the ground and walls the cast stands at | full |
| front | 1.2 to 1.6 | 300 to 500 | barrels, posts, crates, plants that pass in front of the cast | full; may be cropped by the frame |

1. Use at least 3 layers per set, and add a front layer whenever the camera drifts or orbits there.
2. A layer at depth d moves d times as far as the action layer when the camera moves, and its zoom is the camera zoom raised to the power d. Far layers slide slowly; front layers slide fast.
3. Draw every layer as it looks from the set's home camera, in depth-1 units: `Set(home=(x, y, zoom))`. The kit scales each depth so the layers line up at home and slide past each other when the camera leaves it. Without `home`, each layer is drawn in its own depth's coordinates.
4. Mark the layers that must always fill the frame (the sky, the back wall) with `solid=True`.
5. Cast and props live at depth 1 unless the shot says otherwise.

## 3. Light

Light is always two flat tones split by hard diagonal edges.

1. Split every surface into a lit tone and a shadow tone along a hard straight edge. No gradients, no soft shadows.
2. Use one sun angle per set, 25 to 65 degrees from vertical. The example uses 38. Every split in the set runs parallel to it.
3. Keep the lit side and the shadow side the same across the whole set and everyone in it. Characters' shade shapes (style-bible.md 2.3) sit on the set's shadow side.
4. A second plane of a surface (the side of a box against its front) takes the second tone of its side: `lit2` or `shadow2`. Still flat.
5. Cast shadows are hard flat shapes: under ledges and sills, inside door frames, behind figures. `cast_shadow()`.

| Mode | Sky | Lit surfaces | Shadow | Must have |
|---|---|---|---|---|
| night | `night.sky` (blue toward ink) | pink or salmon: `night.lit` (the skin) and `night.lit2` | cobalt: `night.shadow` (the blue) and `night.shadow2` | a pale moon (`moon`) with a soft halo; stars as pale dots and small crosses; lit windows in `interior.shaft` |
| day | `day.sky` (pale blue) | warm: `day.lit` (pale with a little accent) and `day.lit2` | blue-violet: `day.shadow` (blue with a little skin) and `day.shadow2` | a warm sun or a sunny patch; pale clouds |
| interior | none: walls in `interior.room` | one shaft of light from a window or door, falling as a warm patch (`interior.shaft`) on a cool room | `interior.room2` | dust motes drifting in the shaft (`Motes`) |

The moon's halo is the one soft gradient the style allows in a set.

## 4. The glint

Add one sparkle glint on any lamp, coin or blade: a four-point star in the pale, 12 to 20 px across. On set objects use `Twinkle` (it breathes in size about every 1.3 s). On props draw `glint()`. One glint per object, never a cluster.

## 5. Focus

Behind a close-up, throw the set out of focus. Characters and props stay sharp.

| Framing | Set blur |
|---|---|
| CU | 9 px |
| INSERT | 11 px |
| REACTION | 7 px |
| MEDIUM, WIDE | none |

The kit applies this by framing; override with `Shot(defocus=px)`. A layer right behind the actor may stay sharp with `focus=True`. Use it rarely.

## 6. Background life

Something always moves behind the action: smoke, embers, birds, water, flags, a crowd.

1. Give every set at least 2 kinds of life, and keep at least one in view in every shot.
2. Life never stops while a shot is on screen.
3. Life can start on a word: fog that rolls in on "fog" (`Fog(start="w:fog")`).

| Life | Use for | Starting numbers | Kit |
|---|---|---|---|
| Smoke | chimneys, fires, guns, steam, breath in cold air | a puff every 1.1 s, living 3.4 s, rising 60 px | `Smoke(x, y, depth, z, rate, life, rise, size, tone)` |
| Motes | embers off a fire, dust in a light shaft, snow, rain | 14 specks | `Motes(x, y, w, h, n, rise, tone)` |
| Birds | gulls, crows, bats across a sky | 2 or 3 at 50 to 70 px/s, a two-drawing flap | `Birds(y, x0, x1, depth, n, speed, size)` |
| Fog | fog, mist, low cloud, dust, water bands | 4 bands drifting 16 to 44 px/s | `Fog(y, x0, x1, depth, z, speed, height, opacity, start)` |
| Sway | ropes, signs, lanterns, flags, a ship at anchor, a crowd member | about 6 degrees at 0.3 to 0.6 Hz, optional bob | `Sway(fn, x, y, depth, z, amp, hz, bob)` |
| Twinkle | lamps, stars, the glint | period 1.1 to 1.4 s | `Twinkle(x, y, depth, z, size, period)` |

Crowds are extras: single drawings, each on a `Sway` with a small `bob`, never all in step.

## 7. Bounds

1. Give every set `bounds=(x0, y0, x1, y1)` at depth 1: the area any camera may show.
2. Draw every layer so it covers the bounds, plus a margin for parallax.
3. Clamp the camera so it never shows past the edge of a set. The kit clamps automatically; if the audit reports clamped frames, reframe that shot so the clamp is not needed.

## 8. Props

1. Every noun in the script gets a visual: money, letters, weapons, food, animals, tools, documents.
2. Draw props in the same ink and flat colour as everything else, never left as words. A label or a written name never stands in for the object. A letter shows lines of ink squiggles, not readable text.
3. Steps:
   1. Underline every noun in the approved script.
   2. For each, decide: the drawing, its size against a hand, where it lives (held, lying, part of a set layer), and which shot shows it.
   3. Add it to the props row of the design sheet.
4. Metal props get one glint.
5. A held prop hangs on a hand anchor:
   - `pinch` for small things: coins, keys, letters, rings;
   - `grip` for handles: a fish, a sword, a lantern, a bottle neck.
6. Tuck a held prop behind the fingers so a fingertip overlaps its edge. In the kit, give the prop a `z` just under the hand part's z and an offset from the anchor in the hand's frame (`Prop(x=..., y=..., z=6.5)` when arms are z 6 and hands z 7).
7. A held prop flies off when its holder acts shocked (`drop=True`).
8. A prop that appears mid-shot snaps in on a spring at its `appear` time.

## 9. Worked examples

**Courtroom, 1890s, interior.**
- Light: interior. A tall window on the left throws one warm shaft across the floor and the witness box. Sun 32 degrees.
- Layers: back wall with panelling (`planks`) and the window at 0.75; the judge's bench and the gallery rail at 1.0; a front banister post at 1.4.
- Life: dust motes in the shaft, a ceiling fan on a `Sway`, a clerk extra with a bob.
- Glint: the judge's gavel band.
- Props from the script: a gavel, a ledger, a pocket watch.

**Farm, midday.**
- Light: day, sun 50 degrees from upper right. Sky `day.sky`, barn front `day.lit`, barn side `day.shadow`.
- Layers: sky with two pale clouds at 0.15; hills at 0.4; barn and silo at 0.75; the yard at 1.0; a fence post and a hay bale at 1.35.
- Life: a weather vane on a `Sway`, birds, dust motes from a cart, a hen extra.
- Glint: the pitchfork tines.

## 10. Kit notes

```python
SUN = 38
HOME = (0.0, -820.0, 0.88)
STREET = Set("harbour street", PAL, light="night", sun=SUN, bounds=(-1050, -2350, 1050, 700), home=HOME)

@STREET.layer("houses", depth=0.85, z=-40)
def houses(d):
    wall = [(-600, -1400), (-100, -1400), (-100, -300), (-600, -300)]
    P = split_light(d, wall, "night.lit", "night.shadow", sun=SUN, at=0.6)   # returns the fill
    with d.clipped(P):
        masonry(d, wall, course=46)
    d.contour(wall, w=4.4, strokes=2)

STREET.life = [Smoke(-526, -1510, depth=0.85, z=-45), Twinkle(-470, -1150, z=-19, size=20)]
```

1. `split_light(d, poly, lit, shadow, sun, at)`: `at` is where the edge crosses the shape, 0 left to 1 right; `flip=True` puts the shadow on the left.
2. `moon(d, x, y, r, halo=4.2, strength=0.5)` draws the moon and its halo.
3. `SET_VIEWS = [(STREET, Cam(...)), ...]` in sets.py tells `cel.py design` how to show each set on the design sheet.
4. Read `assets/example/sets.py` for two complete night sets (a street with a bell tower, a quay), and copy the patterns, never the sets.
