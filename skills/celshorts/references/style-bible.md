# Style bible

The fixed visual language. The style is an old hand-inked cartoon cel: dip-pen ink over flat paint, a little soft and warm, as if the cel was filmed and printed. Only the story, cast, sets and palette change between videos. When a rule here conflicts with your taste, the rule wins.

Every size assumes a frame 1080 px on its short side (1080x1920 vertical, or 1920x1080 horizontal). For other sizes, scale every px value by short side / 1080.

Contents: 1 Line, 2 Colour, 3 Texture, 4 Faces, 5 Hands, 6 Finish, 7 What gives it away.

## 1. Line

### 1.1 What a line is

1. Thin dip-pen ink. Every line is a filled polygon of varying width, made by one ink function. Draw every line with it.
2. Never use SVG `stroke`, canvas `lineWidth`, CSS borders, Blender line art or any other even-width line tool. The kit writes filled paths only. In any other pipeline, search the SVG or markup for `stroke`: it must find nothing.
3. Ink colour is warm sepia-black `#170b08` for every outline and interior line.
4. The finest strokes go dark red `#4d140a` at 70 to 85 percent opacity, so they read as thin ink soaking into the paint. Use them for wrinkles, fold lines, cloth creases, lid creases and hair partings.
5. Never pure black `#000000`, never navy or blue-black, never grey, never a palette colour as an outline.
6. Light marks on dark areas (stars, glints, highlights on a dark coat) are pale fills, not outlines.

### 1.2 Widths at 1080

| Line | Peak width | Kit call |
|---|---|---|
| Outer contour of a character, prop or building | 4 to 5 px | `d.contour(pts, w=4.2 to 4.9, strokes=2 or 3)` |
| Interior lines of big forms: jaw line, lapel, coat edge, door frame | 3 to 4 px | `d.ink(pts, w=3 to 4)` |
| Small features: lids, nostrils, ear curl, knuckle creases, buttons | 2 to 3 px | `d.ink(pts, w=2 to 3)` |
| Finest strokes, `#4d140a`, 70 to 85 percent | 1.2 to 2 px | `d.fine(pts, w=1.6)` |
| Texture marks: ticks, dots, dashes | 1.4 to 2.2 px | texture helpers, section 3 |

- No line anywhere peaks above 6 px. The outer contour is at most about 1.5 times the interior lines. Thick, even, sticker-style outlines are the most common way this style fails.
- These widths are on screen, in the finished frame, in every framing. A close-up does not get fatter lines. In the kit, `w` is in output pixels and the renderer draws each part at the zoom it appears at, so a 4.5 px contour stays 4.5 px in a wide shot and in a close-up.

### 1.3 The shape of a stroke

1. **Smoothing.** Pass the control points through a centripetal Catmull-Rom spline and resample it about every 2.2 px. Give 4 to 12 control points per stroke. More points make a stiff line.
2. **Pressure.** The width swells toward the middle and drifts slowly along the line by plus or minus 20 percent, about one swell every 42 px. Three profiles:
   - swell (default): thin, full, thin.
   - flick: heavy start, long thin tail. Hair tips, lashes, splashes, speed marks, the tail of a brow.
   - press: thin start, heavy end. A line that lands on a corner or tucks under a form.
3. **Pointed ends.** Every open stroke ends in a point. The start taper takes 22 percent of the length (at least 3 px, at most 46 px). The end taper takes 32 percent (at least 4 px, at most 70 px). No round or square caps.
4. **Wobble.** The centre line drifts sideways by up to 0.5 px, slowly, about one wave every 64 px. The finest strokes use 0.35 px. It reads as a steady hand, never as a zigzag. Never above 1 px.
5. **Closed outlines.** Ink them as 2 or 3 strokes that meet with small overlaps, the way an inker lifts the pen. Never one perfect loop. `d.contour` does this.
6. **Corners.** Characters, props and anything organic stay fully smooth. Sets keep the corners that turn more than about 50 degrees (wall corners, gables, window frames, table edges), so buildings do not melt into blobs. The kit does this with `Set(corner=50)`; characters use none.

### 1.4 Fills under the line

1. Flat colour, one tone per area. No gradients on characters, props or sets in focus.
2. Jitter fill edges by 0.5 to 0.9 px so shapes look hand-cut.
3. Grow each fill about 1 px under its ink line so no gap shows between paint and line.
4. Shade and light are separate flat shapes clipped inside the fill, with hard edges (`with d.clipped(fill): d.poly(...)`).

### 1.5 Line failures

| What you see | Cause | Fix |
|---|---|---|
| Looks like sticker art or vector clip art | Outline above 6 px, or even width | `d.contour` at 4.2 to 4.9 px with 2 or 3 strokes; check the tapers |
| Lines look machine-made | No wobble or no pressure | Use the ink function's defaults; never set wobble or mod to 0 |
| Blunt line ends | SVG stroke, or caps | Draw with the ink function only |
| Soft or blurry lines in a close-up | Part drawn at zoom 1, then scaled up | Draw at the shot's zoom (the kit does) |
| Square corners on a face or hand | Corner threshold applied to a character | Characters use `corner=None` |
| Gables and window frames look like domes | Set drawn fully smooth | `Set(corner=50)` |
| The whole drawing shimmers between frames | A part is not reseeded | Draw every part inside `d.part(name)` so it has its own seed |

## 2. Colour

### 2.1 The lock

Pick 4 or 5 colours per video from the story's world and lock them. Nothing else.

| Slot | Choose | Kit check (`Palette.warnings`) |
|---|---|---|
| blue, exactly 1 | cobalt or periwinkle | hue 200 to 252 |
| skin, exactly 1, the whole cast | hot pink, salmon or orange-red | hue 330 to 25, saturation at least 0.45 |
| pale, exactly 1 | cream or lilac | lightness at least 0.80 |
| accents, 1 or 2 | gold, red or green | gold hue 30 to 56, red 345 to 14, green 70 to 165 |

Every drawn area is one of these colours, a tone derived from them (2.2), the ink, or the caption yellow. Everyone in the cast shares the one skin tone, whatever their age or role.

### 2.2 Derived tones

These are the only other tones. The kit derives them; ask for them by name (`pal["skin.shade"]`). An unknown name raises an error, which stops colour creep.

| Tone | Made from | Use |
|---|---|---|
| `X.shade` for every colour | X mixed 40 percent toward a deep blue-ink (blue: 30 percent toward ink) | the shadow side of X |
| `X.light` for every colour | X mixed 40 percent toward the pale | the lit second plane of X |
| `skin.shade` | skin 30 percent toward the blue, then 12 percent toward ink | where something throws shade on skin |
| `skin.light` | skin 45 percent toward the pale | where fat or bone catches light |
| `eye` | the pale when it is lilac, else a lilac turned from the blue | eye whites, always lilac |
| `mouth`, `tongue`, `gum`, `teeth` | ink red, skin and pale | open mouths (4.5) |
| `nail` | skin shade toward ink | fingernails |
| `fog` | pale 45 percent toward blue | fog, steam, smoke |
| `night.*`, `day.*`, `interior.*` | see set-and-lighting.md section 3 | set light |

### 2.3 Light on skin

1. One darker tone, `skin.shade`, where something throws shade: under hat brims and hair, under the nose and the lower lip, the neck under the jaw, the far side of the face and body from the light, inside the ear, between the fingers, and on the hand in shade.
2. One lighter tone, `skin.light`, where fat or bone catches light: cheekbones and cheek balls, the nose bulb, the brow ridge, the chin ball, a bald dome, the knuckles, a belly.
3. Put the shade on the set's shadow side, with a hard edge, often a diagonal parallel to the set's light split.
4. Per head: 1 big shade shape and 2 to 4 small light shapes. Never a gradient or an airbrushed blush.

### 2.4 The only soft things

The moon's halo, the finish's bloom, see-through fog bands, the out-of-focus set behind a close-up, and the blur inside a whip. Everything else is flat and hard-edged.

### 2.5 Deriving a palette from a story

1. **Find the key light.** When does the story's main scene happen? Night stories use the blue for sky and shadow and the skin tone for lit surfaces. Day stories use a pale blue sky, warm lit surfaces and blue-violet shadows. Interiors use a cool room and one warm shaft.
2. **Pick the blue by mood.** Cobalt (deep and saturated, near `#2e43b5`) for night, sea, cold, danger and uniforms. Periwinkle (lighter and softer, near `#7d8fe3`) for daylight, comedy and sky-heavy stories.
3. **Pick the skin by temperature.** Hot pink (near `#f06a8a`) for loud comedy and vanity. Salmon (near `#ee7a6c`) for warm folk tales and towns. Orange-red (near `#e8553f`) for heat, deserts, fire, rage and drink.
4. **Pick the pale by material.** Cream (near `#f3e2c0`) for paper, bread, sand, bone and warm moonlight. Lilac (near `#e6d9f2`) for snow, ghosts, cold nights, magic and silver.
5. **Pick one accent from the story's key material.** Gold for money, crowns, brass, lamps and fire. Red for blood, wine, banners, uniforms and roses. Green for bottles, forests, poison, banknotes and jade. Add a second accent only when a second material must read on its own.
6. **Check it.** Build the `Palette`, read `.warnings`, render the design sheet, and confirm at thumbnail size that the skin reads against the blue, the pale is the lightest thing on screen, and the accent marks the key prop.
7. **Never reuse** an earlier story's exact palette. `cel.py audit` flags an identical one.

### 2.6 Worked examples

**"A rum-runner hides whiskey in coffins" (1920s, night docks and a candle-lit funeral parlour).**
- Light: night outside, interior shaft inside.
- Blue: cobalt `#2b3fae` for the night water and the undertakers' coats.
- Skin: salmon `#ef7466`, warm lamplight on comic faces.
- Pale: cream `#f2e3c3` for coffin satin, labels and the moon.
- Accents: gold `#d8a13a` for brass handles, lamps and coins; green `#3e8a4f` for the bottles, the story's second key material.
- Result: 5 colours. The parlour's shadows are blue; the window shaft is `interior.shaft`.

**"The dancing plague of 1518" (true event, Strasbourg streets in July heat).**
- Light: day.
- Blue: periwinkle `#7d8fe3` for the pale summer sky and blue-violet shadows.
- Skin: orange-red `#e85a3c` for heat, exhaustion and sunburn.
- Pale: cream `#f4e6c6` for plaster walls and linen.
- Accent: red `#c8333a` for the dancers' shoes and the town banners.
- Result: 4 colours.

**"What if a lighthouse keeper's cat had to keep the light burning" (storm night, lamp room).**
- Light: night outside, one warm shaft from the lamp.
- Blue: cobalt `#3346b8` for storm and sea.
- Skin: hot pink `#f0708f` for the keeper's face and the cat's nose, ears and paw pads.
- Pale: lilac `#e8dcf3` for spray, the beam and the cat's white chest.
- Accent: gold `#e1a33b` for the lamp and the brass.
- Result: 4 colours. Animal fur takes a lock colour (here the blue or the pale), never a new brown.

## 3. Texture

### 3.1 The marks

| Mark | Size at 1080 | Use | Kit |
|---|---|---|---|
| Tick | 5 to 9 px long, 1.4 to 2.2 px wide, slight bend, clusters of 1 to 3, 12 to 20 px apart, within 20 degrees of one direction per surface | skin, plaster, weave, grass, stone grain | `ticks()` |
| Dot | radius 1 to 2 px, 10 to 14 px apart | stipple on stone and sand, freckles | `dots()` |
| Pores | 4 to 9 dots in a loose cluster | nose, cheeks | `pores()` |
| Bristles | 4 px every 7 px | stubble | `stubble()` |
| Dash row | dashes 6 to 7 px with 4 to 6 px gaps, rows 9 to 12 px apart, 1.6 to 1.9 px wide, about 80 percent opacity | fur, wool, knit, felt, tweed | `dash_rows()` |
| Fur edge | dashes about 8 px long every 6 px, pointing out of a contour | fur collars, animal coats, beard edges | `fur_edge()` |

### 3.2 Never

1. Long hatching. No parallel lines longer than about 12 px used for shading or texture. Shade is a flat tone.
2. Cross-hatching, stippled gradients, noise or photo textures, painted brush marks.
3. Texture over a whole surface. Texture covers at most about a quarter of any surface. Leave big areas flat so the shapes read first.

### 3.3 Patterned cloth gets real pattern

| Pattern | Size at 1080 | Kit |
|---|---|---|
| Plaid | bands 6 to 9 px, repeat 28 to 44 px, angled with the garment | `plaid(d, shape, color, color2, spacing, band, angle)` |
| Brocade scrolls | motif about 46 px, repeat about 104 px | `scrolls()` |
| Medallions | 18 to 28 px, repeat 84 to 200 px | `medallions()` |
| Florals | 16 to 20 px, repeat 54 to 62 px | `florals(d, shape, color, center, ...)` |

Clip the pattern to the garment, draw it in lock tones, and give it its own small ink marks.

### 3.4 Materials

| Material | Drawn as | Kit |
|---|---|---|
| Stone | broken course lines (courses about 46 px high, blocks 70 to 140 px long, about 22 percent of joints left open), branching cracks on about 12 percent of blocks | `masonry()`, `crack()` |
| Wood | plank seams about every 64 px, grain ticks along each plank, knots on about a quarter of planks | `planks()` |
| Plaster | sparse ticks, one or two cracks | `ticks()`, `crack()` |
| Metal | flat colour, one light shape, one glint | `glint()` |
| Skin | ticks and pores on nose and cheeks, bristles for stubble | `pores()`, `stubble()` |
| Water | short horizontal dash rows in `blue.light` and `blue.shade` | `dash_rows(angle=0)` |

### 3.5 Density

1. Leads get the most marks. Extras get the same line with fewer marks. Far set layers get the fewest.
2. Marks follow the form: on a face they follow the skull, on cloth the folds, on stone the courses.

## 4. Faces

Head proportions and the cast system are in character-design.md. This section is how each feature is built.

### 4.1 Heads

A big lumpy mass of 10 to 14 control points with uneven bumps. Never a circle or a clean oval. Small features crowded in the middle.

### 4.2 Eyes

1. Small: about 7 to 11 percent of the head's width.
2. Whites are pale lilac (`eye`), never pure white.
3. A hooded upper lid covers part of the eye: neutral 42 percent, joy 55, smug 58, anger 50 tilted down toward the nose, grief 52 tilted up toward the nose.
4. A thick lash line along the lid edge, about 5 to 6 px.
5. The pupil is a solid ink disc, radius about 36 percent of the eye's height. Anger: 22 percent.
6. Shock: the eye becomes a big lilac disc (radius about 62 percent of the eye's width) with a pinprick pupil of about 1.7 px. Fear: a 48 percent disc with a 2.6 px pupil.
7. Blink: the lid closes to a curved lash line.
8. Look variants move the pupils: `+look_l`, `+look_r`, `+look_up`, `+look_down`.
9. Age adds 2 or 3 stacked bags under each eye.

### 4.3 Brows

Solid ink shapes, thick (18 to 26 percent of their length), tapering at the tail. Anger drives them down hard toward the nose. Shock lifts them high off the eyes. Smug raises one. Grief lifts the inner ends.

### 4.4 Nose, ears, folds

1. The nose is the biggest feature: 25 to 50 percent of the head's width. Kinds: bulb, long, hook. It gets `skin.light` on the bulb and a few pores. Anger flares the nostrils.
2. Ears are a C shape with an inner curl, set at eye height or lower.
3. Nose-to-jowl folds are deep, 2.8 to 3.3 px. Forehead lines curve with the skull. Crow's feet are 3 ticks fanning from the outer eye corner.

### 4.5 Mouths

1. A closed mouth is one tapered line with the corners turned for the expression.
2. An open mouth is fully drawn, in this order:
   1. the lip rim in skin or `skin.shade`, with an ink contour;
   2. the dark interior (`mouth`);
   3. the tongue (`tongue`) at the bottom;
   4. both rows of teeth, one by one, each tooth its own pale shape with ink between them;
   5. gums (`gum`) above the upper teeth on a grin.
3. Gold teeth are accent-colour teeth in the same rows.
4. When a mouth opens, the jaw really drops. Everything below the mouth line moves down: chin, jowls, beard, stubble and lower lip. Drop by about 18 to 28 percent of the head's height for shock, 3 to 5 percent for anger, about 6 percent for joy and 3 percent for smug. In the kit, draw the lower face inside `with d.warped(jaw_drop(...))`.
5. Facial hair is solid ink or solid pale with barbed edges: barbs 5 to 7 px long about every 11 px. Never fuzzy, never single strands.
6. A beard or moustache covers a grin unless the smile is wide enough to clear it. Widen the smile past the moustache, or lift the moustache and open the mouth until teeth show below it. Check the smug and joy heads at thumbnail size.

## 5. Hands

1. Every character has two separate hands: one lit (`skin`) and one in shade (`skin.shade`). The shaded hand is the one on the set's shadow side.
2. Build each hand from:
   1. a padded palm block;
   2. four fingers of three segments and a thumb of two, each segment padded (fuller in the middle, pinched at the joints);
   3. crease ticks at the knuckles, 2 or 3 short ticks per joint on the back of the hand;
   4. a short dark nail (`nail`) on each fingertip that stops at the fingertip;
   5. knuckle bumps on the back of the hand;
   6. a ring, in an accent colour, where the character would wear one.
3. A nail drawn past the fingertip turns the hand into a claw.
4. A finger curled past about 100 degrees folds its tip under the knuckle. From the back you see the knuckle bump, not the nail.
5. Draw every hand pose the script needs as its own variant: open, relaxed, point, fist, hold, pinch.
6. A hand holding something grips it. Tuck the prop behind the fingers so a fingertip overlaps its edge. A prop floating on top of a fist reads as stuck on.

## 6. Finish

Run every composed frame through this pass, in this order, before captions. Kit defaults in brackets.

1. Soften the ink by about 1 px (gaussian 0.9 px).
2. Unsharp mask, radius 5 px, 60 percent, threshold 0. Each stroke gets a faint pale rim.
3. Slow, slight mottling of flat fills: brightness varies by about 2.2 percent in cells about 54 px wide, easing to a new pattern every 1.7 s. Fills only, not the ink.
4. Blur the colour channels more than brightness: colour blurred about 2.2 px, brightness left sharp.
5. Shift colour off-register by 2 px (2 px right and 1 px down).
6. Gentle bloom: 14 percent, from areas brighter than 70 percent.
7. Warm tone: red times 1.035, blue times 0.93.
8. Blacks lifted to deep brown (lift red 0.066, green 0.040, blue 0.028).
9. A light vignette: corners about 16 percent darker.
10. Fine grain in brightness only, about 1.1 percent, new every frame.

Fills stay smooth: mottle and grain stay faint enough that a flat area still reads as flat paint. Burn the caption on after the finish so the text stays crisp. Any renderer can use this exact pass: `python scripts/cel.py finish <frames> <out>`.

## 7. What gives it away

Check every still against this list.

| Looks like | Usually because |
|---|---|
| Vector clip art or a sticker | thick even outlines, pure black ink, no wobble |
| A generic modern cartoon | normal face proportions, big eyes, small nose |
| A gradient illustration | soft shading or airbrushed blush on characters |
| An engraving | long hatching or cross-hatching |
| Too many colours | a colour outside the lock; check with `cel.py compare` "colours covering 90 percent" |
| Flat digital art | finish skipped, or captions finished along with the frame |
| A claw | a nail past the fingertip |
| A puppet | a rotated part where a new drawing was needed (character-design.md section 8) |
| Shimmer | a part not reseeded |
