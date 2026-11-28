# celshorts

**Hand-inked cartoon shorts with zero AI images. Your agent draws every line.**

celshorts is an Agent Skill for Claude and other coding agents. Give it a story, a legend or a topic and it makes a 10 to 120 second short in the style of an old inked cartoon cel: script, cast, sets, shots, render, sound and an honest audit.

![License: MIT](https://img.shields.io/badge/license-MIT-e3a63a) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-2e43b5) ![Agent Skill](https://img.shields.io/badge/agent%20skill-Claude%20and%20others-ee6a6c)

[Install](#install) · [How it works](#how-it-works) · [Try the example](#try-the-example) · [Pipelines](#pipelines) · [Credits](#credits)

![Contact sheet of the example story, The Bell Seller](skills/celshorts/assets/example/contact-sheet.jpg)

## Install

Claude Code:

```
/plugin marketplace add BaselAshraf81/celshorts
/plugin install celshorts@celshorts
```

Other agents:

```
npx skills add BaselAshraf81/celshorts
```

Or copy `skills/celshorts` into your agent's skills folder.

It needs Python 3.10 or later with Pillow, numpy and scipy, and ffmpeg with libx264. Check with:

```
python skills/celshorts/scripts/cel.py doctor
```

Optional: `rsvg-convert` (the original pipeline's rasteriser; a builtin one works without it) and `faster-whisper` (exact word times for a voiceover).

## How it works

Ask your agent for a short, for example "make a 60 second cartoon about the dancing plague of 1518". The skill runs eight stages and stops three times for your yes:

0. Intake: story, length, voice, sound pack, references.
1. Script and three titles. You approve.
2. Design sheet: cast, sets and the locked palette. You approve.
3. Shot list and a contact sheet of one still per shot. You approve.
4. Technical plan.
5. Render, stills first.
6. Sound and the final composite.
7. Audit: the measurable rules, the gotchas checklist, and a fidelity score that is never rounded up.

The style is fixed and written down as numbers: dip-pen ink 3 to 5 px wide in `#170b08`, 4 or 5 locked colours, a new picture about every 2.3 s, whips of 4 to 6 frames, faces that change every 0.3 to 0.8 s, and yellow `#ffe21a` captions of 1 to 3 words. Only the story, cast, sets and palette change.

## Try the example

```
python skills/celshorts/scripts/cel.py stills skills/celshorts/assets/example/story.py
python skills/celshorts/scripts/cel.py render skills/celshorts/assets/example/story.py --jobs 3
```

"The Bell Seller" is an 11.6 s test scene. Stills take about a minute and the full render about two minutes on a laptop. The output goes to `skills/celshorts/assets/example/build/`.

## Pipelines

The bundled Python kit is the default and the tested path. It needs no GPU and no browser. The references also cover Remotion, HyperFrames and Blender through the same contract, and every pipeline uses the kit's finish pass (`cel.py finish`), so the old-cartoon look stays the same.

If you render with another tool, give your agent that tool's own skills too. celshorts decides the look, the timing and the approval gates. The renderer's skills know its API:

- Remotion: `npx skills add remotion-dev/skills` (or `npx remotion skills add` inside a Remotion project)
- HyperFrames: `npx skills add heygen-com/hyperframes`
- Blender: a Blender Python (bpy) skill or MCP server, if your agent has one

## What's inside

```
skills/celshorts/
  SKILL.md              the workflow
  references/           style bible, characters, sets and light, narrative, animation,
                        captions and sound, pipelines, quality gates, Claude integration
  scripts/cel.py        the command line
  scripts/celkit/       ink, texture, anatomy, rig, sets, camera, render, finish, captions, sound, audit
  assets/example/       a complete story with its design sheet and contact sheet
  assets/templates/     what `cel.py new` copies into a project
agents/cel-critic.md    a reviewer sub-agent that looks at the frames with fresh eyes
tests/run.py            the checks (about 15 s)
```

## Credits

The style comes from a prompt by @treyscalez. Captions use Fredoka (SIL Open Font License).

Made by [Basel Ashraf](https://baselashraf.com). MIT license.
