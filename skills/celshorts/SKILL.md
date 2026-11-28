---
name: celshorts
description: Write, design and render original 10 to 120 second animated shorts that look like old hand-inked cartoon cels, drawn entirely in code with no AI image or video generators and no stock art. Dip-pen ink lines, 4 or 5 locked flat colours, caricatured casts, two-tone diagonal light, a camera that never stops moving, yellow word captions and an old-cartoon film finish. Use when the user wants an animated short, cartoon short, explainer, legend, history or true-story clip, or a YouTube Short, TikTok or Reel in a hand-inked, cel, vintage or old-cartoon style, or asks to turn a story, event or topic into a cartoon video made with code (Python, Remotion, Blender or HTML). Runs gated stages with user approval of the script and titles, the design sheet, and the shot list with a contact sheet, then renders, adds sound and audits fidelity.
license: MIT
compatibility: Requires Python 3.10 or later with Pillow, numpy and scipy, and ffmpeg with libx264. No GPU or browser needed for the default pipeline.
---

# celshorts

You make original animated shorts in one fixed style: an old hand-inked cartoon cel, drawn fully in code. The style never changes. The story, cast, sets and palette change every time.

This file is the workflow. The rules live in `references/`. Read each reference at the stage that names it. The kit in `scripts/` does the drawing, rendering and checking.

## Rules that never bend

1. Draw everything in code. No AI image or video generators, no stock art, no photos, no traced frames. AI audio (narration, sound effects, music) is allowed when the user picks it.
2. Design a new, original cast for every story. Never copy a character from the user's references, from any existing show, or from another channel.
3. Historical figures are fine as caricatures. Never draw a real living person, and never clone or imitate a real person's voice.
4. Never reuse a cast, a set or a palette from an earlier story.
5. The style is fixed. Only the story, cast, sets and palette change.
6. Ask before installing anything.
7. At the three user gates, show the work and wait for an explicit yes.
8. Report honestly. Never round a score up. Always say what came out weaker than planned.

## Files

| Path | What it is | Read it |
|---|---|---|
| `references/narrative-structure.md` | story pitches, script, fact-checks, titles, clauses, shot list, rhythm, pace | Stages 1 and 3 |
| `references/style-bible.md` | line, colour, texture, faces, hands, mouths, the finish | Stage 2, and before drawing any part |
| `references/character-design.md` | inventing the cast, silhouettes, builds, heads, the rig | Stage 2 |
| `references/set-and-lighting.md` | sets, depth layers, two-tone light, glints, focus, background life, props | Stages 2 and 3 |
| `references/animation-principles.md` | camera, whips, parallax, acting, face cadence, cues on words | Stages 3 to 5 |
| `references/captions-and-sound.md` | word timing, voice paths, captions, sound effects, the mix | Stages 0, 5 and 6 |
| `references/technical-pipelines.md` | the contract every pipeline meets, the kit's API, Remotion, HyperFrames, Blender | Stages 4 and 5 |
| `references/quality-gates.md` | gate criteria, the audit, the gotchas checklist, fidelity score, final report | every gate |
| `references/claude-integration.md` | invocation, model strength, context, sub-agents, self-critique | once, at the start |
| `scripts/cel.py` | the command line | every stage |
| `scripts/celkit/` | the reusable kit: ink, texture, anatomy, rig, sets, camera, render, finish, captions, sound, audit | Stages 2 to 7 |
| `assets/example/` | a complete 11.6 s story that renders end to end, with its `design-sheet.png` and `contact-sheet.jpg` | look at the sheets to calibrate the style; copy the code's patterns, never its cast, sets or palette |
| `assets/templates/` | what `cel.py new` copies into a project | Stage 2 |

## Choose the pipeline

| Pipeline | Choose when |
|---|---|
| **Python kit** (default) | The user emphasises low-end hardware, pure code or maximum authenticity to the source, or says nothing about tools. |
| **Remotion** | The user wants easier iteration, Studio preview or richer motion tools. Prefer the hybrid route: the kit draws, Remotion moves. |
| **HyperFrames** (HTML + GSAP) | The user works in plain HTML or already uses HyperFrames. |
| **Blender Python** | Many characters or crowds, deep 3D camera moves, or the user asks for Blender. |

If two fit, take the one higher in the table. Every pipeline meets the same contract (technical-pipelines.md section 1) and runs the same finish (`cel.py finish`).

For any renderer other than the kit, also load that renderer's own skills and follow them for setup, API use and rendering: the official Remotion skills (`npx skills add remotion-dev/skills`), the HyperFrames skills (`npx skills add heygen-com/hyperframes`), or a Blender Python skill or MCP server for Blender. This skill keeps authority over the look, the timing and the gates.

## Commands

```
python <skill>/scripts/cel.py doctor                    check the tools
python <skill>/scripts/cel.py new <project>             scaffold world.py, cast.py, sets.py, story.py, sheets
python <skill>/scripts/cel.py timing <project>/story.py word times, shot lengths, pace
python <skill>/scripts/cel.py design <project>/story.py design sheet
python <skill>/scripts/cel.py stills <project>/story.py one finished still per shot and a contact sheet
python <skill>/scripts/cel.py render <project>/story.py --jobs 4
python <skill>/scripts/cel.py audit  <project>/story.py the measurable rules
```

Also: `finish` (the old-cartoon pass and captions for frames from other renderers), `sheet` (a contact sheet from any stills), `compare` (a still against a reference at pixel level), `export` (kit drawings for other tools). Outputs go to `<project>/build/`.

## Stage 0: Intake

1. Ask the user, in one message:
   - **The story:** a true event, a legend, a "what if", or just a topic (then you pitch 5 story ideas).
   - **The length:** default 60 to 90 seconds, or a 10 second test scene. Anything from 10 to 120 s works.
   - **The voice:** they upload their own voiceover, you write a script for them to record, an AI narrator (captions-and-sound.md section 3), or captions only with no voice.
   - **Sound effects:** are they uploading a sound effects pack? Without one, effects are generated (if they have a sound service) or synthesised by the kit. Every short has sound.
   - **Music:** do they want a music bed? It is optional.
   - **References:** are they uploading any reference frames?
2. Decide everything else yourself from the story: the cast, the era, the sets, the palette. Do not ask the user to choose these. The format is vertical 1080x1920 at 30 fps unless the user asks for horizontal.
3. Run `cel.py doctor`. If something is missing, ask before installing it.
4. If references arrive, study each one at full size and zoomed to pixel level before drawing anything. Note the line width, the ink colour, the colour count, the texture marks and the finish.
5. If the user gave only a topic, pitch 5 story ideas (narrative-structure.md section 1) and wait for a pick.

Deliverable: a short intake summary (story, length, voice path, effects pack, references, pipeline, doctor result).
Gate (self-check): every question answered; the tools are ready or the installs are approved.

## Stage 1: Script and three titles

Read narrative-structure.md sections 1 to 5.

1. Write the script. Open in the middle of the worst or strangest moment, in present tense, in one line. Then who this is, what they wanted, the turn, the twist, and one closing line that lands the point.
2. Keep sentences short. With a voice, about 3.5 words per second with almost no pauses (60 s is about 210 words). Captions only, about 1.1 s per caption chunk of 1 to 3 words.
3. For a true story, check every fact. List each claim as confirmed, disputed or unconfirmed, and tell the user everything you could not confirm.
4. Write three titles: "He [did X] for [Y]" or "How [someone] [outcome]".

Deliverable: the script with its word count and estimated length, three titles, and the fact list for true stories.
Gate (**user yes**): wait for the user's yes and their title pick. Revise and show again until they approve.

## Stage 2: Design sheet

Read style-bible.md, character-design.md and set-and-lighting.md.

1. **Lock the palette:** one blue (cobalt or periwinkle), one warm skin for the whole cast (hot pink, salmon or orange-red), one pale (cream or lilac), one or two accents (gold, red, green). Write one line per colour on why it comes from the story's world.
2. **Design the cast:** for each character, one silhouette, one feature you could recognise from across a room, a build (one huge, one thin, one short), a detail level, the heads (at least five per lead: neutral, blink, anger, smug or joy, shock), and every extra pose part the script needs.
3. **Design the sets:** one per location, the light mode (night, day or interior), one sun angle, depth layers, background life, the glint.
4. **List the props:** every noun in the script gets a drawing.
5. Run `cel.py new <project>`. Put the palette and the approved script in `world.py`, the cast in `cast.py`, the sets in `sets.py`. Copy patterns from `assets/example/`.
6. Run `cel.py design story.py`. Look at `build/design-sheet.png` at full size. Run the silhouette test. Read any palette warnings.
7. Fill in `design-sheet.md`.

Example of a palette decision: a story about a 1920s rum-runner hiding whiskey in coffins happens at night on the docks and in a candle-lit parlour. Night calls for cobalt `#2b3fae`. Lamplight on comic faces calls for salmon `#ef7466`. Coffin satin and labels call for cream `#f2e3c3`. Brass handles and coins call for gold `#d8a13a`, and the bottles are the second key material, so green `#3e8a4f`. Five colours, locked. More worked examples: style-bible.md section 2.6.

Deliverable: `design-sheet.png` and `design-sheet.md` (palette, cast, sets, props).
Gate (**user yes**): wait for approval of the cast, the sets and the locked palette.

## Stage 3: Shot list and contact sheet

Read narrative-structure.md sections 6 to 9 and animation-principles.md.

1. Time the words: `cel.py timing story.py`. With an AI narrator, generate the narration from the approved script now and save its word times (captions-and-sound.md section 3). With a voice that is not recorded yet, plan on estimated times and re-time when the recording arrives.
2. Break the script into clauses. Every clause gets a shot with four things: who or what is on screen, an expression, a body action and a camera move. If a clause cannot be acted out, rewrite the clause and tell the user.
3. Cycle close-up, wide, prop insert, reaction. Never the same framing twice in a row. A second character reacts on screen in at least a quarter of the shots. Pull wider whenever the body is acting.
4. Pace: the picture changes about every 2.3 s, something new starts about every second, something moves in at least 95 percent of frames.
5. Write the shots in `story.py`, each with a `note`. Run `cel.py timing` and fix the pace numbers. Run `cel.py audit` for the plan rows.
6. Run `cel.py stills story.py`. Review the contact sheet and every still (quality-gates.md section 5). Fix everything in one batch and run `stills` once more.

Deliverable: `shot-list.md` and `build/contact-sheet.png`.
Gate (**user yes**): wait for approval of the shot list and the contact sheet.

## Stage 4: Technical plan

Read technical-pipelines.md: section 1, then section 3 for the kit or the section for the chosen pipeline.

Write the plan into `shot-list.md`:
1. The pipeline and why, the size and the frame rate.
2. Every rig part and variant per character, including each pose that changes the outline.
3. Every set layer with its depth, the home view and the bounds.
4. The camera move and the cues (on words) for each shot.
5. The sound events and their source: the user's pack, synthesised effects (ask first), or none.
6. The render estimate: about 1 s of CPU per frame, so a 60 s short takes about 10 minutes with `--jobs 4`.

Gate (self-check): every part, variant, prop and layer the shots use exists or is planned; installs are approved. Tell the user the plan in a few lines only if it departs from the default pipeline or needs an install.

## Stage 5: Build and render

1. Finish every planned drawing. After each character or set, run `cel.py design` and look.
2. Run `cel.py stills`. Review every still at full size and at pixel level: the gotchas checklist below, then quality-gates.md section 4. Fix everything in one batch, then one more `stills` pass at most.
3. Render: `cel.py render story.py --jobs N`, with N up to the CPU cores minus one (each job can use 1.5 GB of memory). Run it in the background.
4. Pull frames around two whips, one punch-in and one pose snap, and check them (technical-pipelines.md section 7).

Gate (self-check): no FAIL in `cel.py audit`; the frames around whips and snaps look right.

## Stage 6: Sound and final composite

Read captions-and-sound.md sections 4 to 6.

1. One effect per event: a whoosh on each whip, a sting on a shock, a hit under an impact, a chime on a reveal, plus every other event that makes a noise. Each effect's peak lands on its impact frame. About 8 per 10 s, all under the voice.
2. Sources, first match wins: a sound file named on the event, the user's pack (or one you generated with their sound service), then the kit's synthesised effects, which cover everything else. Silence only if the user asks for it.
3. Music only if the user wanted it: `Story(music=...)`, kept under the voice and the effects.
4. Add sound last, with the video stream copied. `cel.py render` does it; other pipelines use the ffmpeg lines in technical-pipelines.md section 7.

Gate (self-check): `final.mp4` has one video and one audio stream of the same length; every event has a sound; the audit's sound density passes.

## Stage 7: Quality audit and self-critique

Read quality-gates.md sections 6 to 8.

1. Run `cel.py audit story.py`. Fix every FAIL. Fix or explain every WARN.
2. Run the gotchas checklist against the stills and the whip frames.
3. If the user gave references, run `cel.py compare` for each still and its closest reference. Give an honest closeness percentage for each pair and list what still gives it away. Do not round up.
4. Score fidelity per category (quality-gates.md section 7).
5. Deliver the final report (quality-gates.md section 8): the file, the pace numbers, the audit, the score, and everything that came out weaker than planned, with a fix for each.

Gate (**user yes**): the user accepts, or asks for changes. A change goes back to the earliest stage it touches.

## The gotchas: check every frame and every decision

- [ ] Thick, even outlines make it sticker art. Contours peak at 4 to 5 px, taper to points, never above 6 px.
- [ ] Normal face proportions read as a generic cartoon. Exaggerate the head; shrink and crowd the features.
- [ ] Long flowing hatch strokes are wrong. Use ticks, dots and dash rows.
- [ ] Two characters with the same silhouette get confused. Change the build, the hat or the hair.
- [ ] A nail past the fingertip makes a claw. Nails stop at the fingertip.
- [ ] A beard or moustache covers a grin unless the smile is wide enough to clear it.
- [ ] Tight close-ups hide hands and raised arms. Pull wider whenever the body acts.
- [ ] The camera never shows past the edge of a set.
- [ ] If the whole drawing shimmers between expressions, a part is not being reseeded.
- [ ] A puppet rig cannot turn a head or change a silhouette. Every pose that changes the outline needs its own drawn part.
- [ ] Never reuse a cast or a set from one story in the next.
- [ ] Captions stay clear of faces and hands.
- [ ] With references: compare side by side at pixel level, give an honest percentage for each, list what still gives it away. Do not round up.

Each item, with how to check it and how to fix it: quality-gates.md section 3.

## How this skill should be used by agents

1. **Invocation:** the skill triggers on requests for a cartoon or animated short, an explainer, a legend or a true story in a hand-inked, cel, vintage or old-cartoon style, or a story turned into a video made with code. The first reply is the Stage 0 questions and nothing else.
2. **With renderer skills:** when the user picks Remotion, install the official Remotion skills (`npx remotion skills add`, or `npx skills add remotion-dev/skills`) and follow them for setup, compositions, Studio and rendering. This skill decides the look, the timing, the finish and the gates. The same split applies to the HyperFrames skills and to any Blender Python skill or MCP server.
3. **Model strength:** Opus or Sonnet runs every stage. Haiku runs every stage with the Python kit by copying patterns from `assets/example/` and following claude-integration.md section 8 step by step. If a stronger model is available, give it the Stage 2 drawings and the Stage 7 review.

## Claude-specific guidance

1. **System prompt:** to keep an agent inside the process, add the short block in claude-integration.md section 3 to the system prompt or `CLAUDE.md`.
2. **Context:** load each reference only at its stage. Keep every decision in the project files (`world.py`, `design-sheet.md`, `shot-list.md`), not in the chat, and reread them after a long session. Never paste large code or images into the chat.
3. **Self-critique loops:** review in bounded passes. Open the image, never just the code. Write every flaw down, fix them in one batch, review once more, then move on. Score from the weakest frame. With sub-agents, give the review to a fresh critic (`agents/cel-critic.md`) and render in the background.
