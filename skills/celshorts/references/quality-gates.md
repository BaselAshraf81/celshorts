# Quality gates

The pass criteria for every stage, the measurable audit, the gotchas as an active checklist, the still review, the fidelity score and the final report.

Contents: 1 Gates, 2 The audit, 3 The gotchas checklist, 4 Style rules by eye, 5 Still review, 6 Reference comparison, 7 Fidelity score, 8 The final report, 9 Review loops.

## 1. Gates

Three gates wait for the user's explicit yes. The rest are self-checks: run them, fix what fails, and move on only when they pass.

| Stage | Gate | Pass when |
|---|---|---|
| 0 Intake | self-check | story, length, voice option, effects pack, music and references are all answered; `cel.py doctor` says ready, or the user approved the installs |
| 1 Script and titles | **user yes** | the user approves the script and picks a title; every unconfirmed fact was reported |
| 2 Design sheet | **user yes** | the user approves the cast, the sets and the locked palette on the design sheet |
| 3 Shot list and contact sheet | **user yes** | the user approves the shot list and the contact sheet of one still per shot |
| 4 Technical plan | self-check | every shot's parts, variants, props and set layers exist or are planned; installs are approved; the render time is estimated |
| 5 Build and render | self-check | stills reviewed (section 5); no FAIL in the audit's plan rows; the full render finished |
| 6 Sound and composite | self-check | every event has a sound and the density passes; `final.mp4` has one video and one audio stream of equal length |
| 7 Audit | **user yes** | no FAIL; every WARN explained; the fidelity score and the weaker-than-planned list delivered |

A yes means the user said yes, approved, go, or picked an option. Silence, a question or "maybe" is not a yes. A change request sends the work back to the earliest stage it touches: a new line in the script reopens Stage 1, a new character reopens Stage 2.

## 2. The audit

`cel.py audit story.py` checks every rule a number can catch. FAIL blocks delivery. WARN must be fixed or explained to the user. Run it after `timing` for the plan rows and after `render` for all of them.

| Rule | PASS | Otherwise |
|---|---|---|
| Script density (voice) | 3.1 to 3.9 words per second | WARN |
| Captions only | 0.95 to 1.25 s per chunk | FAIL |
| Caption chunks | every chunk 1 to 3 words | FAIL |
| Picture changes about every 2.3 s | average shot 1.8 to 2.8 s | WARN |
| No long holds | no shot over 4 s | WARN |
| Never the same framing twice in a row | no repeats | FAIL |
| Rhythm | CU, WIDE, INSERT and REACTION all used | WARN |
| A second character reacts | in at least 25 percent of shots | FAIL |
| No hard cuts | every shot after the first whips in | FAIL |
| Sound density | 6 to 10 effects per 10 s | WARN |
| Palette | 1 blue, 1 skin, 1 pale, 1 or 2 accents, all in range | WARN |
| Heads per lead | neutral, blink, anger, shock, and smug or joy | FAIL |
| Two hands per lead | parts `hand_l` and `hand_r` | WARN |
| Motion (after render) | something moves in at least 95 percent of frames | FAIL |
| Captions clear of faces and hands (after render) | no frame without a clear spot | WARN |
| Camera inside the set (after render) | never clamped | WARN |
| Face changes (after render) | longest hold 0.9 s or less | WARN, naming the drawing and the variant to add |
| Reuse | no cast, set or palette shared with an earlier story | listed as REUSE |

Other pipelines: measure the same numbers by hand from the shot list and the frames, and report them in the same table.

## 3. The gotchas checklist

Run every item against every still, the whip frames and every design decision. Each item: what to check, then the fix.

1. **Thick outlines make it look like sticker art.**
   Check: zoom a contour to 400 percent. It must peak at 4 to 5 px, taper to points and vary in width. `cel.py compare` reports line width (median, 90th percentile).
   Fix: contour `w` 4.2 to 4.9 with 2 or 3 strokes; never above 6 px.
2. **Normal face proportions read as a generic cartoon.**
   Check: the head is 30 to 45 percent of a lead's height; the eye-nose-mouth cluster spans 35 to 50 percent of the head's width; the eyes are small and the nose is big.
   Fix: grow the head, shrink and crowd the features.
3. **Long flowing hatch strokes are wrong.**
   Check: no parallel lines longer than about 12 px used as shading anywhere.
   Fix: flat shade tones plus ticks, dots and dash rows.
4. **Two characters with the same silhouette will be confused.**
   Check: the silhouette test at 64 px tall (character-design.md section 3).
   Fix: change the build, the hat or the hair.
5. **A nail past the fingertip turns a hand into a claw.**
   Check: every visible nail at 400 percent stops inside the fingertip.
   Fix: shorten the nail.
6. **A beard or moustache covers a grin unless the smile clears it.**
   Check: on the smug and joy heads at thumbnail size, teeth or the smile line show.
   Fix: widen the smile past the moustache, or lift the moustache and open the mouth.
7. **Tight close-ups hide hands and raised arms.**
   Check: every shot where the body acts (fist up, recoil, pointing) shows the hands.
   Fix: pull wider, to MEDIUM or WIDE.
8. **The camera must never show past the edge of a set.**
   Check: no empty corners or cut-off layers, including in whip frames. The audit reports clamped frames.
   Fix: reframe, or extend the layers and the bounds.
9. **If the whole drawing shimmers between expressions, a part is not reseeded.**
   Check: step through an expression change frame by frame. Only the changed part may differ.
   Fix: wrap every part in `d.part(name)` and draw randomness only from `d.r()`.
10. **A puppet rig cannot turn a head or change a silhouette.**
    Check: every pose that changes the outline (overhead arm, turned head, bent body) is its own drawing, not a rotated part.
    Fix: draw the part variant.
11. **Do not reuse a cast or a set from one story in the next.**
    Check: the audit's REUSE lines; your own memory of earlier stories.
    Fix: redesign the character or the set.
12. **Keep captions clear of faces and hands.**
    Check: every still and the audit's caption row.
    Fix: reframe the shot or aim the face higher.
13. **Compare against references honestly.**
    Check: if the user gave references, compare every still side by side at pixel level (section 6).
    Fix: nothing to fix here. Give an honest percentage per pair, list what still gives it away, and do not round up.

## 4. Style rules by eye

Check these on every still, then on the whip frames.

| Area | Must be true | Reference |
|---|---|---|
| Ink | warm sepia-black, finest strokes dark red and see-through; never pure black or navy | style-bible.md 1.1 |
| Colour | only the lock and its derived tones; flat fills; no gradients on characters | style-bible.md 2 |
| Eyes | small, hooded, lilac whites, thick lash line | style-bible.md 4.2 |
| Mouths | open mouths fully drawn: lip rim, interior, tongue, every tooth, gums on a grin; the jaw drops with chin and beard | style-bible.md 4.5 |
| Hands | two hands, one lit and one shaded, padded joints, crease ticks, short nails, knuckles, rings | style-bible.md 5 |
| Light | two flat tones split by hard diagonals; the right night, day or interior scheme | set-and-lighting.md 3 |
| Glint | one sparkle on each lamp, coin or blade | set-and-lighting.md 4 |
| Focus | the set is out of focus behind close-ups, inserts and reactions | set-and-lighting.md 5 |
| Props | every noun drawn, none left as words | set-and-lighting.md 8 |
| Life | something moves behind the action in every shot | set-and-lighting.md 6 |
| Finish | soft ink with a pale rim, mottled fills, colour off register, warm, lifted blacks, vignette, fine grain | style-bible.md 6 |
| Captions | yellow, rounded, dark outline, lower middle, 1 to 3 words, crisp | captions-and-sound.md 3 |

## 5. Still review

1. Open the contact sheet. Check the rhythm (framings alternate, reactions appear), the colour lock (no stray hues) and the silhouettes.
2. Open every still at full size. Run sections 3 and 4.
3. Crop to 400 percent on four places in at least three stills: a face, a hand, a line end, a caption edge. Check line taper, ink colour, nail length, lilac whites, the caption outline.
4. Pull the frames around two whips, one punch-in and one pose snap (technical-pipelines.md section 7). A whip is one streak, the snap overshoots and settles, nothing shimmers.
5. Write every flaw down before fixing anything, then fix them all in one batch.

## 6. Reference comparison

When the user gave reference frames:

1. Study each reference at full size and at pixel level before drawing (Stage 0).
2. For each still, pick the closest reference by framing and run:

```
python <skill>/scripts/cel.py compare build/stills/03-coin.png refs/ref-2.png
```

   It writes a side-by-side at full size with 4x crops of the busiest areas, and prints line width, ink colour, ink share, colours covering 90 percent of the frame, grain, colour register shift, vignette and black level for both.
3. Look at both images yourself. The numbers support your judgement; they do not replace it.
4. Give an honest closeness percentage for each pair and list what still gives it away, most visible first.
5. Do not round up. A still that is 73 percent close is reported as 73, not 75 or "about 80".

## 7. Fidelity score

Score the video against the style bible, category by category, from the weakest still in each category, not the best.

| Category | Weight | Score 0 to 100 from |
|---|---|---|
| Line | 12 | widths, taper, wobble, ink colour |
| Colour and light | 10 | the lock, flat fills, the light scheme, diagonals |
| Cast design | 12 | caricature, silhouettes, builds, features, age as structure |
| Faces and expressions | 10 | eyes, brows, mouths, jaw drops, head count |
| Hands | 6 | two hands, construction, nails, grips |
| Texture | 6 | ticks, dots, dash rows, patterns, materials, density |
| Sets and props | 10 | layers, life, glints, focus, every noun drawn |
| Finish | 8 | every step of the pass, captions crisp on top |
| Camera and transitions | 8 | never still, whips, punch-ins, clamping |
| Acting and timing | 10 | snaps, presets, face cadence, cues on words, pace |
| Captions | 4 | the spec and the placement |
| Sound | 4 | events, peaks on impact, density, under the voice |

Anchors for each category:

| Score | Means |
|---|---|
| 100 | indistinguishable from the reference style at pixel level |
| 80 | right at full size; a tell shows at pixel level |
| 60 | clearly the style, with one obvious tell at full size |
| 40 | the style is partly there; several tells |
| 20 | a different style |

1. The total is the weighted average. Report it with no rounding up: 76.4 is reported as 76.
2. No category scores above 90 without a reference comparison that supports it.
3. List the two lowest categories and what would raise each.

## 8. The final report

Deliver this at Stage 7, short and plain:

```
final.mp4: 62.4 s, 1080x1920, 30 fps, build/final.mp4
Pace: average shot 2.2 s, motion in 99.6 percent of frames, 8.1 effects per 10 s
Audit: 15 pass, 1 warn (captions had no clear spot on 4 frames in shot 12)
Fidelity: 76 (lowest: hands 60, texture 65)
References: still 3 vs ref 2: 71 percent; gives it away: thinner grain, softer line ends
Weaker than planned:
1. Shot 7: the councillor's raised fist is cropped. Fix: pull to MEDIUM.
2. Shot 15: the doctor's shock face holds 1.1 s. Fix: add shock+look_l.
```

Tell the user anything that came out weaker than planned, even when the audit passes.

## 9. Review loops

1. Review in bounded passes: one batched review, one batch of fixes, one confirming review. Then move on.
2. If a FAIL survives two passes, stop and tell the user what is failing and why, with the options.
3. Never mark a gate passed to keep moving. Never change a number in a report to make it pass.
