# Character design

How to invent a cast for a story and build each character as a rig. How each feature is drawn (eyes, mouths, hands, line) is in style-bible.md sections 4 and 5.

Contents: 1 Rules, 2 Cast from the script, 3 Silhouette test, 4 Proportions, 5 Age and weight, 6 Detail levels, 7 Expression heads, 8 The rig, 9 Worked example, 10 Kit notes.

## 1. Rules

1. Design a new, original cast for every story.
2. Never copy a character from the user's references, from any show, film, game, comic or mascot, or from another channel. References teach the style, never the characters.
3. Historical figures are fine as caricatures. Never draw a real living person, even when asked. Offer an invented stand-in instead.
4. Never reuse a character from an earlier story, even renamed. `cel.py audit` records each story's cast and flags reuse.
5. Caricature, not anatomy. Every choice below pushes away from realistic proportions.

## 2. Cast from the script

1. List every role the script puts on screen:
   - the lead (the "he" or "someone" of the title);
   - the foil (who the lead acts against);
   - the reactor (the second character who reacts on screen in at least a quarter of the shots; often the foil);
   - extras (crowd, guards, buyers).
2. Keep the cast small. 2 or 3 characters for 10 to 30 s, 2 to 4 for 60 to 90 s, up to 5 for 120 s. Extras do not count.
3. Vary the build across the cast: one huge, one thin, one short. With only two characters, use two of the three.
4. Give every character one feature you could recognise from across a room: a huge jaw, a long nose, a moustache, gold teeth, a hat, a hairstyle. Other good ones: a towering wig, giant ears, one great eyebrow, a belly, an eyepatch, a cane, a scarf.
5. Write a one-line brief per character: role, build, silhouette, the across-the-room feature, era costume, detail level. Example: "Ormond, lead: huge, square jaw, black walrus moustache, gold tooth, flat cap, watchman's coat; full detail."
6. Pick costumes from the story's era and place. Every costume uses lock colours only.
7. Run the silhouette test (section 3) before drawing any detail.

## 3. Silhouette test

1. Fill each character's outline in solid ink and shrink it to 64 px tall.
2. Put the cast side by side. Each must be identifiable by outline alone.
3. If two characters match, change the build, the hat or the hair. Never fix it with colour or detail.
4. Do the same for one character's poses. A pose that does not change the outline will not read; push it further or draw a new part.

The design sheet (`cel.py design`) shows each character full size and posed; shrink it to check.

## 4. Proportions

Normal face proportions read as a generic cartoon. Exaggerate the head and shrink the features.

| Measure | Range | In the example |
|---|---|---|
| Head height, leads | 30 to 45 percent of standing height | Ormond about 33 percent |
| Head shape | lumpy mass, 10 to 14 points, bulk where the personality is | Ormond's jaw is wider than his crown |
| Eye-nose-mouth cluster | 35 to 50 percent of the head's width, a little below the middle | |
| Cluster offset | shifted toward the side the character faces | `FX = 20` for Ormond facing right |
| Eye width | 7 to 11 percent of the head's width | |
| Nose | 25 to 50 percent of the head's width, the biggest feature | Ormond's bulb nose |
| Hands | about as long as the face from brow to chin | |

Head shapes by personality: a jaw wider than the crown (brute, boss), a tall dome (thinker, snob), a long narrow face (sour, sly), a pear (glutton), a flat-topped block (soldier), an egg tilted forward (nosy).

Builds:

| Build | Proportions |
|---|---|
| Huge | shoulders 1.5 to 2 times the head's width, a belly, short legs |
| Thin | shoulders about as wide as the head, a long neck, tall |
| Short | 60 to 75 percent of the tallest character's height, head 40 to 50 percent of height |

## 5. Age and weight are structure

Draw age and weight as forms, not as colour or texture.

| Trait | Drawn as |
|---|---|
| Age | jowls, a second chin, deep nose-to-jowl folds, 2 or 3 stacked bags under the eyes, wrinkles that follow the skull (curved forehead lines, crow's feet), long ear lobes, thinning hair |
| Weight | belly overhang, chin rolls, cheeks pushing over the collar, sausage fingers, small feet |
| Youth | fewer marks and a smoother contour, but still a big head and small eyes |
| Wear | stubble, a broken nose, a scar tick, a missing or gold tooth |

## 6. Detail levels

Leads get full detail. Extras get the same line with fewer marks.

| Level | Heads | Hands | Marks | Rig |
|---|---|---|---|---|
| Lead | 5 or more, plus look and talk variants | two, every pose the script needs | pores, stubble, folds, bags, patterned clothes | full jointed rig |
| Reactor | neutral, blink and every expression it acts | two | some folds and texture | full or simplified rig |
| Extra | one or two drawings | as drawn | the same line, no pores, 1 or 2 folds, plain clothes | a single drawing with a breathing bob |

## 7. Expression heads

Each lead needs at least five heads: neutral, blink, anger, smug or joy, shock. Add grief or fear if the story needs them. Any expression held longer than 0.8 s also needs `+look_l`, `+look_r` or `+talk` variants, so the face can keep changing (animation-principles.md section 6).

| Head | Eyes | Brows | Mouth | Jaw drop | Also |
|---|---|---|---|---|---|
| neutral | lid 42 percent, pupil 36 percent | level | closed line | none | |
| blink | closed to a lash curve | level | as neutral | none | |
| smug | heavy lid 58 percent, pupils to one side | one raised | closed smile or a sliver of teeth, corners up | about 3 percent | cheek light pushed up |
| joy | lid 55 percent | raised | open grin: both rows of teeth, gums | about 6 percent | cheeks up |
| anger | lid 50 percent tilted down to the nose, small pupils (22 percent) | driven down hard to the nose | open, teeth clenched or shouting | 3 to 5 percent | flared nostrils |
| shock | big lilac discs with pinprick pupils | lifted high | wide open: lip rim, interior, tongue, every tooth | 18 to 28 percent | chin, jowls and beard drop with it |
| fear | lilac discs, smaller, small pupils | inner ends up | open, teeth showing | about 10 percent | |
| grief | lid 52 percent tilted up to the nose | inner ends up | corners down | small | |

Heads with a moustache or beard: check that the smug and joy grins clear it (style-bible.md section 4.5).

## 8. The rig

Build each lead as a jointed cut-out. Each part sits on its own transparent layer with its own pivot.

| Part | Parent | Pivot | z | Notes |
|---|---|---|---|---|
| body | none | between the feet | 0 | legs, coat or dress, belt |
| collar or shoulders | body | base of the neck | 5 | neck and lapels; hides the head joint |
| head | collar | neck | 10 | one drawing per expression |
| arm_l, arm_r | body | shoulder | 6 | the shaded arm uses `blue.shade`; add an "up" variant for a raised fist |
| hand_l, hand_r | arm | wrist | 7 | one drawing per pose; one lit, one in shade |
| extra pose parts | as needed | | | every pose that changes the outline |

Rules:

1. A puppet rig cannot turn a head or change a silhouette. Every pose that changes the outline needs its own drawn part. A fist raised overhead is an "up" arm drawing, not a hanging arm rotated 150 degrees. A head turned away, a body bent double, a character sitting: each is its own drawing.
2. Each part has its own pivot and sits on a canvas padded left and right, so rotation never clips it. The source pipeline renders parts at 2x. The kit goes further and draws every part at the zoom its shot needs, so lines stay 3 to 5 px.
3. Reseed at the start of every part. Each part draws from a fixed seed made from its names, so it redraws identically every frame and only what you change moves. If the whole drawing shimmers between expressions, a part is not being reseeded.
4. Draw parts in their own coordinates with the pivot at (0, 0). The head is drawn upward from the neck (negative y).
5. Extras can be single drawings with a breathing bob (a `Sway` with `bob`, or a `Char` with one part).

## 9. Worked example

Story: the dancing plague of 1518 (a true event). The script follows the first dancer, the city council that answers the plague, and a doctor.

| Character | Role | Build | Across-the-room feature | Costume | Level and heads |
|---|---|---|---|---|---|
| Frau Troffea (historical, caricatured) | lead | thin, very tall, long neck | towering white coif and red shoes | linen dress, apron with florals | lead: neutral, blink, joy (a manic grin while dancing), shock, anger, grief (exhausted); extra parts: arms flung up, one leg kicked, body bent back |
| The councillor (invented) | foil | huge, pear-shaped, three chins | a gold chain of office and a fur hat | brocade gown with scrolls | lead: neutral, blink, smug, shock, anger |
| The doctor (invented) | reactor | short, round | huge round spectacles and a long pale barbed beard | dark gown with dash-row wool | reactor: neutral, blink, shock, smug, fear |
| Dancers, musicians | extras | mixed | none needed | plain | one drawing each, breathing bob or sway |

Checks: three builds (thin, huge, short); three different hats or headwear (coif, fur hat, bare head with beard); the silhouette test passes because the coif and the pear shape differ at 64 px.

## 10. Kit notes

```python
HERO = Char("ormond", PAL, lead=True, height=1010)     # a unique name per story

@HERO.part("body", z=0)
def body(d, v): ...                                     # v is the variant name

HERO.part("head", parent="collar", at=(0, -24), z=10, tags=["face"],
          variants=["neutral", "blink", "smug", "smug+look_r", "joy", "anger", "shock"])(draw_head)
HERO.face = (30, -190)     # middle of the face in head coordinates, for aiming close-ups
HERO.part("arm_r", parent="body", at=(212, -520), z=6, side=1)(draw_arm)   # side: -1 left, 1 right
```

1. `parse_variant("smug+look_r")` returns `("smug", {"look_r"})`. Pass the whole variant string to `eye`, `brow` and `mouth`; they read it.
2. `tags=["face"]` and `tags=["hand"]` mark the parts captions must avoid.
3. Arms take an `out` angle in poses: 0 hangs down, about 60 is flung out, 140 to 150 is overhead. Overhead needs an "up" arm variant (rule 8.1).
4. Custom acts go in `Char(acts={...})` or straight into a cue as a dict: `{part: {angle, dx, dy, sx, sy, out, variant}}` plus `breath`, `chuckle`, `drop` and `slow`. The presets are in animation-principles.md section 4.
5. Anatomy helpers: `eye`, `brow`, `nose`, `ear`, `fold`, `bags`, `forehead_lines`, `crows_feet`, `jaw_drop`, `mouth`, `barbed`, `hair_mass`, `moustache`, `hand`. Read `assets/example/cast.py` for a full lead (Ormond) and a reactor (Mags), and copy the patterns, never the characters.
