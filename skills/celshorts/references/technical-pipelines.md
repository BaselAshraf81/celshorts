# Technical pipelines

The contract every pipeline must meet, how to choose one, and how to build in each: the bundled Python kit (default), Remotion, HyperFrames, Blender, and hybrids where the kit draws and another tool moves the drawings.

Contents: 1 The contract, 2 Choosing, 3 Python kit, 4 Remotion, 5 HyperFrames, 6 Blender, 7 ffmpeg lines.

## 1. The contract

Whatever draws the frames, the video must meet all of these. The kit meets them by default.

| # | Rule | How to check |
|---|---|---|
| C1 | 1080x1920 at 30 fps (1920x1080 only if the user asked for horizontal) | `ffprobe final.mp4` |
| C2 | No AI image or video generators, no stock art, no photos, no traced frames. Every pixel is drawn by code | your own build files |
| C3 | Every line is a filled variable-width polygon from one ink function (style-bible.md section 1). No SVG `stroke`, no even-width line tools | search the markup for `stroke`; look at a line end at 400 percent |
| C4 | A fixed random seed, reseeded at the start of every body part | render one frame twice and compare; diff must be zero |
| C5 | Each lead is a jointed cut-out rig: parts on their own layers with their own pivots, one head per expression, a new part for every pose that changes the outline | the design sheet |
| C6 | Lines stay 3 to 5 px on screen in every framing: draw parts at (or near) the zoom they are seen at, never blow up a small drawing | `cel.py compare` "line width px" on a close-up still |
| C7 | Sets in depth layers; per frame, each layer drawn straight to the output size with one affine (animation-principles.md section 3) | an orbit shot shows layers sliding |
| C8 | The finish runs on the whole composed frame (style-bible.md section 6), then the captions are burned on top | captions are crisp; lines have a pale rim |
| C9 | Word times first; every shot, cue and caption hangs on them | `cel.py timing` |
| C10 | Camera never still, whips of 4 to 6 frames, no hard cuts | step through every shot change |
| C11 | One mp4 per shot, libx264 at CRF 17, whips inside the shot files | `ffprobe` each shot |
| C12 | Shots joined with the concat demuxer and stream copy | section 7 |
| C13 | Sound added last with the video stream copied | section 7 |
| C14 | The measurable rules pass (`cel.py audit`, or the same numbers by hand) | quality-gates.md section 2 |

## 2. Choosing

| Pipeline | Choose when | Needs |
|---|---|---|
| **Python kit** (default) | The user emphasises low-end hardware, pure code or maximum authenticity to the source, or says nothing about tools | Python 3.10 or later, Pillow, numpy, scipy, ffmpeg with libx264. No GPU, no browser |
| **Remotion, hybrid** | The user wants easier iteration, Studio preview or richer motion tools, and the kit's look | Node 18 or later, Remotion, plus the Python kit for the drawings, the finish and the captions |
| **Remotion, all TypeScript** | As above, and the user wants everything in one TypeScript codebase | Node, Remotion; the Python kit only for `cel.py finish` |
| **HyperFrames** (HTML + GSAP) | The user works in plain HTML, or already uses HyperFrames | Node, HyperFrames; the kit for the finish |
| **Blender Python** | Many characters or crowds, deep 3D camera moves around a set, or the user asks for Blender | Blender 3.6 or later; the kit for drawings and the finish |

1. If two fit, pick the one higher in the table.
2. Ask before installing anything. `cel.py doctor` shows what the Python kit has.
3. Every pipeline uses the kit's finish (`cel.py finish`), so the old-cartoon pass is identical everywhere.
4. Load the chosen renderer's own skills: the official Remotion skills (`npx skills add remotion-dev/skills`), the HyperFrames skills (`npx skills add heygen-com/hyperframes`), or a Blender Python skill or MCP server, for setup, API details and rendering. This skill decides the look, the timing and the gates. Theirs decide how to use their tool.

## 3. Python kit

### 3.1 Setup

```
python <skill>/scripts/cel.py doctor
```

It checks Python, Pillow, numpy, scipy, ffmpeg with libx264, the rasteriser, Whisper and the caption font, and prints `ready` or what is missing. Missing Python packages: `pip install pillow numpy scipy` (ask first).

### 3.2 A project

```
python <skill>/scripts/cel.py new <project folder>
```

| File | Holds | Stage |
|---|---|---|
| `world.py` | the locked palette (`PAL`) and the approved script (`SCRIPT`) | 1, 2 |
| `cast.py` | every character (`Char`) and prop drawing | 2 |
| `sets.py` | every set (`Set`), its layers and life, and `SET_VIEWS` for the design sheet | 2 |
| `story.py` | the shots, `STORY` and `CAST` | 3 |
| `design-sheet.md` | the written design decisions | 2 |
| `shot-list.md` | the shot table and the Stage 4 plan | 3, 4 |
| `audio/`, `sfx/`, `refs/` | the voiceover, the effects pack, reference frames | 0 |

`cel.py` reads three module-level names from `story.py`: `STORY` (the `Story`), `CAST` (a list of `Char`) and `SET_VIEWS` (a list of `(Set, Cam)`). Outputs go to `build/` next to `story.py`.

The templates run as soon as they are scaffolded, with placeholder drawings. Replace every placeholder before the design gate. Read `assets/example/` for a complete story: copy its patterns, never its cast, sets or palette.

### 3.3 Drawing API

Every drawing function receives `d`, a `Drawing`. Coordinates are design units (du): 1080 du across the short side of the frame at zoom 1. Widths (`w`, `length`, `rad`) are in screen pixels.

| Call | Does |
|---|---|
| `with d.part("skull"):` | reseeds for one body part; draw the same part with the same name in every variant |
| `d.r()` | the part's `random.Random`; the only source of randomness |
| `d.px(v)` | converts screen px to du at this drawing's zoom |
| `d.fill(pts, color, jitter=0.9, grow=1.0, smooth=True, opacity=1.0)` | a flat fill with hand-cut edges; returns the polygon for clipping |
| `d.poly(pts, color, opacity=1.0)` | an exact polygon, no smoothing or jitter (shade shapes inside a clip) |
| `d.ink(pts, w=4.0, closed=False, taper=(0.22, 0.32), pressure=None, wobble=0.5, color="ink", opacity=1.0)` | one dip-pen stroke; `pressure`: None (swell), `"flick"`, `"press"`, or a list of widths 0 to 1 |
| `d.fine(pts, w=1.6, opacity=0.78)` | the finest strokes in `#4d140a` |
| `d.contour(pts, w=4.2, strokes=3)` | a closed outline inked as 2 or 3 overlapping strokes |
| `d.dot(x, y, rad=1.6)`, `d.tick(x, y, angle, length=7, w=2.2, bend=0.25)` | single marks |
| `with d.clipped(poly):` | everything inside is clipped to the polygon |
| `with d.warped(fn):` | everything inside is warped by `fn(points)`; use `jaw_drop(...)` for open mouths |
| `d.anchors["pinch"] = (x, y)` | a named point a prop can hang on |

Texture helpers (style-bible.md section 3): `ticks`, `dots`, `pores`, `stubble`, `dash_rows`, `fur_edge`, `crack`, `masonry`, `planks`, `plaid`, `scrolls`, `medallions`, `florals`, `glint`. Anatomy helpers (character-design.md section 10): `eye`, `brow`, `nose`, `ear`, `fold`, `bags`, `forehead_lines`, `crows_feet`, `jaw_drop`, `mouth`, `barbed`, `hair_mass`, `moustache`, `hand`. Shapes: `ellipse(cx, cy, rx, ry, n)`, `blob(cx, cy, rx, ry, r, lumps)`, `mirror_x(pts)`.

### 3.4 Story API

| Object | Signature | Notes |
|---|---|---|
| `Palette` | `Palette(blue, skin, pale, accents={"gold": "#e3a63a"}, name)` | `pal["skin.shade"]`; `.warnings`; unknown tones raise `KeyError` |
| `Char` | `Char(name, palette, lead=True, height=1000, acts=None)` | `@char.part(name, parent, at, z, tags, variants, side)`; `char.face = (x, y)` |
| `Set` | `Set(name, palette, light="night", sun=38, life=(), bounds, home, corner=50)` | `@set.layer(name, depth, z, solid, focus)`; `set.life = [...]` |
| life | `Smoke`, `Fog`, `Motes`, `Birds`, `Twinkle`, `Sway` | set-and-lighting.md section 6 |
| `Cam` | `Cam.push`, `Cam.pull`, `Cam.drift`, `Cam.orbit`, `Cam.punch_in` | animation-principles.md section 1 |
| `Actor` | `Actor(char, x, y, scale=1, flip=False, cues=[(time, act)], z=0, start="calm", cadence=True)` | `.aim(*acts, zoom, eyes=0.38)`, `.where(part, act, point)` |
| `Prop` | `Prop(name, fn, x, y, z=20, scale=1, on=(who, hand, anchor), appear=0, drop=True, spin=0)` | held: `x, y` offset from the anchor, `z` under the hand tucks it behind the fingers |
| `Shot` | `Shot(name, set, framing, cam, actors, props, words=(first, last), seconds, defocus, whip, sfx, note)` | `framing`: CU, WIDE, INSERT, REACTION or MEDIUM; `sfx=[(time, kind or file)]` |
| `Story` | `Story(title, palette, script, shots, size=(1080, 1920), fps=30, seed=7, voice, sfx_pack, synth_sfx=True, music, music_db=-18, captions=True, upper_captions=False, out="build", finish={})` | audio paths are relative to the story folder; `finish` overrides the finish defaults |

Times in cues, props, punch-ins and fog starts are seconds from the shot's start, or words: `"w:coin"`, `"w12"`.

### 3.5 Commands

| Command | Stage | Writes |
|---|---|---|
| `cel.py doctor` | 0 | nothing |
| `cel.py new <folder>` | 2 | the project files |
| `cel.py timing story.py` | 1, 3 | nothing; prints word times, shots, pace, captions, sound events |
| `cel.py design story.py` | 2 | `build/design-sheet.png` |
| `cel.py stills story.py [--at 0.55]` | 3, 5 | `build/stills/NN-name.png`, `build/contact-sheet.png` |
| `cel.py render story.py [--jobs N] [--shots 2,5]` | 5, 6 | `build/shots/*.mp4`, `video.mp4`, `mix.wav`, `final.mp4`, `report.json` |
| `cel.py audit story.py` | 7 | prints PASS, WARN, FAIL rows; updates the reuse registry |
| `cel.py finish <frames> <out> [--script s.txt] [--voice v.wav]` | 5 (other pipelines) | finished frames, captions burned on after the pass |
| `cel.py sheet <stills> <out.png>` | 3 (other pipelines) | a contact sheet from any folder of stills |
| `cel.py compare <still> <ref>` | 7 | a side-by-side at full size and pixel level, plus metrics |
| `cel.py export story.py <out> [--zooms 1,1.6,3.6]` | 4 (hybrids) | every part variant, prop and set layer as PNG, plus `rig.json` |

`--shots` takes shot names or 1-based numbers and re-renders only those shot files, for review (`build/shots/`). It does not rebuild `final.mp4`; run `render` without `--shots` for that.

### 3.6 How the kit meets the source build

| Source build rule | In the kit |
|---|---|
| Python writes SVG, rsvg-convert rasterises it | `raster.to_svg` writes filled paths only; rsvg-convert, resvg or cairosvg rasterise them when installed; otherwise a builtin Pillow rasteriser fills the same polygons |
| Pillow and numpy composite, ffmpeg encodes, 1080x1920, 30 fps | `render.Compositor`; `Story(size, fps)` |
| Word times from Whisper, or spread by length; 1.1 s per chunk with no voice | `timing.time_words` |
| One ink function: Catmull-Rom smoothing, pressure, tapered ends, wobble; never SVG stroke | `Drawing.ink`; `fill`, `fine` and `contour` build on it |
| A reusable kit: ink, ticks, dash rows, fur, cracks, masonry, scrolls, medallions, fingers, teeth, lidded eyes, jaw-drop warp | `texture.py`, `anatomy.py` |
| Jittered polygon edges; a fixed seed reseeded at every body part | `fill(jitter=)`; `d.part()` seeds from the story seed plus the part's names (blake2b) |
| A jointed cut-out rig: each part on its own transparent layer with its own pivot, on a padded canvas, rendered at 2x | `Char.part`; each part is rasterised alone on a padded canvas at the zoom its shot needs, which is 2x for close-ups and more for inserts, so lines stay 3 to 5 px |
| Extras as single drawings with a breathing bob | a `Char` with one part, `lead=False` |
| Sets in depth layers for parallax | `Set.layer(depth=)`, `Set(home=)` |
| Per frame: pose the joints, multiply by the camera, draw each layer straight to the output with one affine | `Compositor.compose`: one affine paste per layer and part |
| The finish on the whole frame, then the captions | `Finisher`, then `Captioner.burn` |
| One mp4 per shot, libx264 CRF 17, whips inside; concat demuxer with stream copy; sound last with the video copied | `render.render_shot`, `render.render` |

Two details that matter:
1. Each part and layer is drawn once per shot, at the shot's zoom (the geometric mean of its smallest and largest zoom), and the camera moves over that drawing. Lines stay within about 15 percent of their designed width across the shot.
2. Set layers in a close-up are drawn at half resolution and blurred, then scaled up once, because they are out of focus anyway.

### 3.7 Rasterisers

Order of preference: `rsvg-convert` (the source pipeline), `resvg`, `cairosvg`, then `builtin` (Pillow, 4x supersampled, needs nothing else). Force one with the environment variable `CELKIT_RASTER=rsvg|resvg|cairosvg|builtin`. All of them fill the same polygons, so the look matches.

### 3.8 Speed

Measured with the builtin rasteriser on a mid-range laptop, on the bundled example (11.6 s, 348 frames, 6 shots):

| Job | Time |
|---|---|
| `stills`, empty cache | about 65 s |
| `stills`, warm cache | about 10 s |
| `render --jobs 3` | about 127 s (about 1 s of CPU per frame per job) |

1. Estimate about 1 s of CPU per frame. A 60 s short is 1800 frames: about 30 min on one job, about 8 to 10 min with `--jobs 4`.
2. Each job's cache can use up to 1.5 GB of memory. Use `--jobs` up to the CPU cores minus one, and lower it if memory runs short.
3. The cache lives in `build/cache` and keys on the kit's code and the story folder's `.py` files, so any code change redraws what changed. Stale caches are deleted on the next run.
4. Iterate with `stills` and `render --shots`, never with full renders.

### 3.9 Troubleshooting

| Message or symptom | Cause | Fix |
|---|---|---|
| `KeyError` naming a tone | a colour name outside the palette | use a lock colour or a derived tone (style-bible.md 2.2) |
| palette warnings | a lock colour outside its hue or lightness range | pick a colour inside the range |
| audit: clamped frames | the camera wanted to show past the set's edge | reframe the shot, or widen the set and its bounds |
| audit: captions blocked | no clear caption band in that shot | aim the face higher (`aim(eyes=0.32)`) or pull wider |
| audit: long face hold | an expression without look or talk variants | add `expr+look_l`, `expr+look_r` or `expr+talk` heads |
| a part jumps between frames | drawn outside `d.part`, or random calls outside `d.r()` | wrap every part; use only `d.r()` |
| a held prop floats on the hand | the prop draws above the hand | `Prop(z=hand_z - 0.5, x=..., y=...)` |
| out of memory | too many jobs | lower `--jobs` |

## 4. Remotion

Use Remotion when the user wants easier iteration, Studio preview or richer motion tools. Install the official Remotion skills first (`npx remotion skills add`, or `npx skills add remotion-dev/skills`) and follow them for project setup, compositions and rendering.

### 4.1 Two routes

1. **Hybrid (recommended):** the kit draws, Remotion moves. Run `cel.py export story.py public/cel --zooms 1,1.6,3.6`. It writes every part variant, prop and set layer as a PNG and a `rig.json` with pivots, parents, z order, anchors, layer depths, set home matrices and life settings. In Remotion, place each PNG with its pivot, pick the zoom closest to the shot's zoom so lines stay 3 to 5 px, and rebuild the background life from the life settings.
2. **All TypeScript:** draw in SVG with the ink function below. Never use `stroke`.

### 4.2 Building blocks

Seeded randomness per part (C4). Remotion's `random(seed)` is deterministic:

```ts
import { random } from "remotion";
export const rand = (key: string) => random(key);   // key = `${storySeed}/${character}/${part}/${n}`
```

The ink function (C3). Points are in design units; `zoom` is the shot's screen pixels per design unit; `w` is the peak width in screen pixels:

```ts
type P = [number, number];

function smooth(pts: P[], spacing: number): P[] {
  const out: P[] = [];
  const e = [pts[0], ...pts, pts[pts.length - 1]];
  for (let i = 1; i < e.length - 2; i++) {
    const [p0, p1, p2, p3] = [e[i - 1], e[i], e[i + 1], e[i + 2]];
    const n = Math.max(1, Math.ceil(Math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / spacing));
    for (let k = 0; k < n; k++) {
      const t = k / n, t2 = t * t, t3 = t2 * t;
      out.push([0, 1].map((j) => 0.5 * (2 * p1[j] + (p2[j] - p0[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
        + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t3)) as P);
    }
  }
  out.push(pts[pts.length - 1]);
  return out;
}

function noise(rand: (k: string) => number, key: string, x: number, period: number): number {
  const i = Math.floor(x / period), f = x / period - i, u = f * f * (3 - 2 * f);
  const a = rand(`${key}/${i}`), b = rand(`${key}/${i + 1}`);
  return (a + (b - a) * u) * 2 - 1;
}

// One dip-pen stroke as a filled path: smoothing, pressure, pointed ends, slight wobble.
export function inkPath(pts: P[], key: string, rand: (k: string) => number, w = 4, zoom = 1): string {
  const C = smooth(pts, 2.2 / zoom);
  const s = [0];
  for (let i = 1; i < C.length; i++) s.push(s[i - 1] + Math.hypot(C[i][0] - C[i - 1][0], C[i][1] - C[i - 1][1]));
  const L = s[s.length - 1] || 1, Lpx = L * zoom;
  const tin = Math.min(Math.max(0.22 * Lpx, 3), 46) / Lpx;
  const tout = Math.min(Math.max(0.32 * Lpx, 4), 70) / Lpx;
  const left: P[] = [], right: P[] = [];
  C.forEach((p, i) => {
    const u = s[i] / L;
    let width = Math.min(1, u / tin) ** 0.55 * Math.min(1, (1 - u) / tout) ** 0.75;
    width *= 1 + 0.2 * noise(rand, `${key}/p`, s[i] * zoom, 42);
    const half = (Math.max(0, width) * w) / 2 / zoom;
    const a = C[Math.max(0, i - 1)], b = C[Math.min(C.length - 1, i + 1)];
    const len = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    const nx = -(b[1] - a[1]) / len, ny = (b[0] - a[0]) / len;
    const wob = (0.5 * noise(rand, `${key}/w`, s[i] * zoom, 64)) / zoom;
    const cx = p[0] + nx * wob, cy = p[1] + ny * wob;
    left.push([cx + nx * half, cy + ny * half]);
    right.push([cx - nx * half, cy - ny * half]);
  });
  const ring = [...left, ...right.reverse()];
  return "M" + ring.map(([x, y]) => `${x.toFixed(2)} ${y.toFixed(2)}`).join(" L") + " Z";
}
// <path d={inkPath(jaw, "7/ormond/head/jaw", rand, 4.5, shotZoom)} fill="#170b08" />
```

For closed outlines, split the loop into 2 or 3 overlapping runs and ink each one. Compute paths once per shot with `useMemo`, keyed on the shot's zoom, never per frame.

The pose snap (animation-principles.md section 4). Do not use Remotion's `spring()` for pose changes: it starts from rest and takes several frames to arrive.

```ts
export const snap = (from: number, to: number, t: number) =>
  t < 0 ? from : to + (to - from) * 0.2 * Math.exp(-t / 0.11) * Math.cos(2 * Math.PI * 3.2 * t);
// t = (frame - cueFrame) / fps
```

The camera for one layer at depth `d` (C7), with `transformOrigin: "0 0"` and a frame 1080 px on its short side:

```ts
export const layerTransform = (cam: { x: number; y: number; zoom: number; rot: number }, d: number) =>
  `translate(540px, 960px) rotate(${cam.rot}deg) scale(${Math.pow(cam.zoom, d)}) translate(${-cam.x * d}px, ${-cam.y * d}px)`;
```

Whips (C10): offset the camera for the last 2 frames of a shot and the first 3 of the next. For a blur-whip, shift sideways by `direction * 1080 * 1.4 * ph * ph` px; for a zoom-whip, multiply the zoom by `1 + 1.4 * ph * ph`, where `ph` runs 0 to 1 into the cut and back out. Wrap only the whip frames in `<CameraMotionBlur samples={10} shutterAngle={360}>` from `@remotion/motion-blur`, around an `<AbsoluteFill>`, so each whip frame is one streak. Remotion warns the blur can shift colours, which is why it stays on the whip frames only.

Background focus: wrap set layers in CU, INSERT and REACTION shots in a CSS `filter: blur(9px)` (11 and 7 px; set-and-lighting.md section 5).

### 4.3 Finish, captions and encoding

Remotion renders the picture only, with no captions. The kit adds the finish, then the captions, so both match the Python pipeline exactly.

```
npx remotion render src/index.ts Short out/raw --sequence --image-format=png --image-sequence-pattern="f-[frame].[ext]"
python <skill>/scripts/cel.py finish out/raw out/finished --script script.txt --voice audio/voice.wav
```

Then encode one mp4 per shot from the finished frames, join and add sound (section 7). For review stills, render chosen frames with `--frames=31,96,160 --sequence --image-format=png`, finish them the same way (the frame number in each file name keeps the caption timing right), and build a contact sheet with `cel.py sheet`.

## 5. HyperFrames

HyperFrames renders HTML with seekable animation to deterministic video. Install its skills (`npx skills add heygen-com/hyperframes`) and follow them for the composition format, the CLI and rendering.

1. Draw in inline SVG `<path>` fills from the ink function above (plain JavaScript; drop the types). For randomness, hash the key:

```js
function rand(key) {
  let h = 2166136261;
  for (const c of key) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); }
  let t = (h >>> 0) + 0x6d2b79f5;
  t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
}
```

2. Or use the hybrid route: `cel.py export` PNGs placed as `<img>` elements with their pivots.
3. Drive the whole scene from one function of time: a paused GSAP timeline registered for the composition, with one tween across the full length whose `onUpdate` calls `render(tl.time())`. `render(t)` sets every transform with the same formulas as the kit (snap, camera, parallax, whips). GSAP is the seekable clock; the formulas keep the motion identical to the kit's.
4. Render without captions, at the highest quality the CLI offers. If it cannot write PNG frames, render an mp4 at CRF 12 or lower and split it with `ffmpeg -i raw.mp4 out/raw/f-%05d.png`.
5. Then `cel.py finish --script`, encode per shot, join and add sound, as in section 4.3 and section 7.

## 6. Blender

Use Blender for many characters, crowds, or deep camera moves around a set.

1. Draw with the kit: `cel.py export story.py export/ --zooms 1,2,4`.
2. Build each part as a plane with its PNG (Import Images as Planes, or `bpy` planes with an image texture), using an emission shader so Blender's lights never touch the colours. The light is drawn in.
3. Set Color Management to View Transform "Standard", Look "None". Filmic and AgX change the locked colours.
4. Parent each part to an empty at its pivot, following `rig.json` (parent, at, z). Swap expression and pose variants by keyframing which plane renders, with constant interpolation.
5. Place set layers at depths with an orthographic camera and the parallax formula, or use a perspective camera and scale each layer so it fills the same frame at the home view.
6. Key every pose change with the snap formula by inserting one keyframe per frame for 0.4 s after each cue.
7. Turn on motion blur only for whip frames.
8. Render a PNG sequence with no captions, then `cel.py finish --script`, encode per shot, join and add sound (section 7).

## 7. ffmpeg lines

One mp4 per shot from finished frames, frames `start` to `start + count - 1` (match `%05d` to the digits in your file names):

```
ffmpeg -framerate 30 -start_number 0 -i out/finished/f-%05d.png -frames:v 62 -c:v libx264 -crf 17 -pix_fmt yuv420p -r 30 out/shots/01.mp4
```

Join the shots with the concat demuxer and stream copy. `list.txt` holds one line per shot, `file 'shots/01.mp4'`:

```
ffmpeg -f concat -safe 0 -i list.txt -c copy video.mp4
```

Add sound last, with the video copied:

```
ffmpeg -i video.mp4 -i mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest final.mp4
```

Pull frames around a whip or a snap for review (1080x1920 PNGs):

```
ffmpeg -ss 1.9 -i final.mp4 -frames:v 8 review/whip-%02d.png
```
