# Claude integration

How agents should invoke and run this skill: model choice, system prompts, context, sub-agents, self-critique and tool calls.

Contents: 1 How agents use this skill, 2 Model strength, 3 System prompt, 4 Context, 5 Sub-agents, 6 Self-critique, 7 Tool calls, 8 Playbook for smaller models.

## 1. How agents use this skill

1. **Invocation.** The skill loads when the user asks for an animated short, a cartoon short, an explainer, or a legend, history or true-story clip in a hand-inked, cel, vintage or old-cartoon style, or asks to turn a story or topic into a cartoon video made with code. The user can also name it: "use celshorts".
2. **The first reply** is Stage 0 only: the intake questions in one message (SKILL.md, Stage 0). Do not write a script, pick a palette or open a file before the answers come back.
3. **Stay in the stages.** Never skip a user gate, even when the user seems in a hurry. If they say "just make it", confirm once that they want to skip the reviews, then run the gates as self-checks and still show the script, design sheet and contact sheet in the final report.
4. **With the official Remotion skills.** Install them when the user picks Remotion (`npx remotion skills add`). Follow them for project setup, compositions, Studio and rendering. Follow this skill for the look, the timing, the gates and the finish. When they disagree on how a video should look, this skill wins; on how to use the Remotion API, they win.
5. **With the HyperFrames skills.** The same split (`npx skills add heygen-com/hyperframes`).
6. **With Blender.** Load a Blender Python (bpy) skill or MCP server if the agent has one, with the same split.
7. **With audio services.** For AI narration, sound effects and music, connect ElevenLabs (its hosted MCP or `npx skills add elevenlabs/skills`) or another service the user picks (captions-and-sound.md section 3). Use only their audio tools, never their image or video generation.
8. **With other motion or design skills.** They may help with tooling. They never override the style bible.

## 2. Model strength

| Model class | Can do | Watch for |
|---|---|---|
| Opus | every stage, new kit drawings from scratch, other pipelines | over-polishing: keep review passes bounded (section 6) |
| Sonnet | every stage with the Python kit | inventing helpers that do not exist; check the API tables in technical-pipelines.md section 3 |
| Haiku | every stage with the Python kit, by copying patterns from `assets/example/` and the templates | follow section 8 exactly; use a stronger model for the Stage 2 drawings if one is available |

Rendering costs no model time: the scripts do the work. Spend the stronger model on Stage 2 (cast and set drawings) and Stage 7 (honest review), where judgement matters most.

## 3. System prompt

Paste this into a system prompt, a `CLAUDE.md` or a steering file to keep an agent inside the process:

```
When making a hand-inked cel cartoon short, follow the celshorts skill.
- Run its stages in order: intake, script and titles, design sheet, shot list and contact sheet,
  plan, render, sound, audit.
- Wait for my explicit yes after the script, the design sheet and the contact sheet.
- Draw everything in code with its kit. No AI images, stock art or photos.
- New cast, sets and palette every story. Never draw a real living person.
- Ask before installing anything.
- Report honestly. Give fidelity percentages without rounding up, and tell me what came out weaker.
```

## 4. Context

1. **Read references at the stage that needs them,** not all at once:

| Stage | Read |
|---|---|
| 0 | SKILL.md only; captions-and-sound.md sections 2 and 3 when the user asks about voices |
| 1 | narrative-structure.md sections 1 to 5 |
| 2 | style-bible.md, character-design.md, set-and-lighting.md |
| 3 | narrative-structure.md sections 6 to 9, animation-principles.md |
| 4 | technical-pipelines.md (section 3 for the kit, or the section for the chosen pipeline) |
| 5 | quality-gates.md sections 3 to 5 |
| 6 | captions-and-sound.md sections 4 to 6 |
| 7 | quality-gates.md sections 6 to 8 |

2. **Keep decisions in files, not in the conversation.** The approved script goes in `world.py`, the design decisions in `design-sheet.md`, the shot list in `shot-list.md` and each `Shot(note=...)`. After a long session, reread those files instead of the chat history.
3. **Never paste large code or images into the chat.** Show the user the PNGs and short summaries.
4. **Look at images in order:** the contact sheet first, then full-size stills, then 400 percent crops. A thumbnail hides most flaws.
5. **When the context is getting long,** write a short status note in `shot-list.md` (approved stages, open issues, next step) and continue from it.

## 5. Sub-agents

If the harness supports sub-agents:

1. **Drawing:** one sub-agent per character or per set in Stage 2, in parallel. Give each the palette, its one-line brief, the relevant style-bible sections, the example file to copy patterns from, and the file it owns. Each runs `cel.py design` and looks at its own result.
2. **Critic:** after `stills`, start a fresh sub-agent with no build history (`agents/cel-critic.md` in this repo, if installed). Give it the contact sheet, the stills folder, quality-gates.md and style-bible.md, and ask for the gotchas checklist, the style rules by eye and a fidelity score. A fresh context judges more honestly than the agent that drew the frames.
3. **Rendering:** run `cel.py render` in the background and keep talking with the user. Never poll in a tight loop; check when the render reports back.
4. Merge sub-agent work through files, never by pasting their output into each other's prompts.

## 6. Self-critique

1. **Bounded passes.** Review, fix everything you found in one batch, review once more, move on. More passes cost the user money and rarely help.
2. **Write the flaws down before fixing.** A list of 6 flaws fixed together beats 6 rounds of one fix each.
3. **Judge from the image, not the code.** "The code looks right" is not a review. Open the PNG.
4. **Score from the weakest frame,** not the best one (quality-gates.md section 7).
5. **Do not round up.** Not the fidelity score, not the closeness to references, not the audit.
6. **Tell the user what came out weaker than planned,** even when every check passes.

## 7. Tool calls

1. Run the kit with the skill's own path: `python <skill>/scripts/cel.py <command> <project>/story.py`. Run it from any folder; outputs go next to `story.py`.
2. Run `cel.py doctor` once per session before building.
3. Read PNGs with the file-reading tool to see them. Crop with a one-line Pillow call when you need pixel level.
4. Run full renders in the background. A 60 s short takes about 10 minutes with `--jobs 4`.
5. On Windows, call `python` (or `py`) and make sure `ffmpeg` is on the PATH; `--jobs` works there too.
6. Never install packages, Whisper, rasterisers, Node tools or Blender without asking.

## 8. Playbook for smaller models

Follow these steps exactly. Each one is small and checkable.

1. Scaffold with `cel.py new <folder>`. Never start from an empty file.
2. Open `assets/example/` next to your project. For every new thing you draw, find the closest thing in the example and copy its pattern: a head from `_ormond_head`, an arm from `_ormond_arm`, a hand from `_ormond_hand`, a wall from `sets.py`. Change the shapes, names and colours; keep the structure.
3. Change one part at a time. After each part, run `cel.py design story.py` and look at the design sheet.
4. Use only functions listed in technical-pipelines.md section 3. If you need something that is not there, build it from `d.fill`, `d.ink` and `d.contour`.
5. Ask for colours by tone name (`"skin.shade"`), never by hex.
6. Draw every body part inside `with d.part("name"):`.
7. Give every Shot a `note` with the four things: who or what, expression, body action, camera move.
8. Run `cel.py timing story.py` after every change to the shots, and fix the pace before rendering.
9. When a command fails, read the last line of the error, then the troubleshooting table (technical-pipelines.md section 3.9).
10. At every user gate, stop and wait. Do not start the next stage in the same reply.
