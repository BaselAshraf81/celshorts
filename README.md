# celshorts

**Old hand-inked cartoon shorts. Zero AI images. Your agent draws every line in code.**

Give Claude a story, a legend or just a topic. It writes the script, invents the cast, inks every frame in Python, adds the sound and renders a 10 to 120 second vertical short.

![License: MIT](https://img.shields.io/badge/license-MIT-e3a63a) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-2e43b5) ![Agent Skill](https://img.shields.io/badge/agent%20skill-Claude%20and%2070%2B%20agents-ee6a6c)

[Install](#install) · [What you get](#what-you-get) · [Sound](#sound) · [Try the example](#try-the-example) · [Credits](#credits)

![celshorts example: The Bell Seller, an 11 second test scene](docs/preview.webp)

## Install

Claude Code:

```
/plugin marketplace add BaselAshraf81/celshorts
/plugin install celshorts@celshorts
```

Cursor, Codex, OpenCode and 70+ other agents (needs Node 22.20+):

```
npx skills add BaselAshraf81/celshorts
```

Then ask:

> Make a 60 second cartoon short about the dancing plague of 1518.

It needs Python 3.10+ and ffmpeg: `pip install pillow numpy scipy`, and ffmpeg from `winget install Gyan.FFmpeg`, `brew install ffmpeg` or `sudo apt install ffmpeg`. The agent checks with `cel.py doctor` and asks before installing anything.

## What you get

- **A script** that opens on the worst moment, with three titles and a fact check for true stories. You approve it.
- **A design sheet** with a new caricatured cast, the sets and 4 or 5 locked colours. You approve it.
- **A shot list** with a contact sheet of one still per shot. You approve it.
- **The short:** dip-pen ink, two-tone light, a camera that never stops, whip transitions, yellow word captions and an old film finish.
- **Sound on every event**, and narration if you want it.
- **An honest audit:** the measurable rules, a 13-point gotchas checklist and a fidelity score that is never rounded up.

Every rule is a number: ink 3 to 5 px wide in `#170b08`, a new picture about every 2.3 s, whips of 4 to 6 frames, faces that change every 0.3 to 0.8 s, captions of 1 to 3 words. Only the story, cast, sets and palette change.

## Sound

- **Narration:** your own recording, a script for you to record, an AI narrator, or captions only. For AI voices, connect ElevenLabs (in Claude Code: `claude mcp add --transport http elevenlabs https://api.elevenlabs.io/v1/mcp`) or run a free local voice model. Original voices, or your own cloned voice, never anyone else's.
- **Effects:** every whip, shock, impact and reveal gets one, peaking on its frame. They come from your pack, a pack generated for the story, or effects the kit synthesises.
- **Music:** optional, mixed under the voice.

## Try the example

```
python skills/celshorts/scripts/cel.py stills skills/celshorts/assets/example/story.py
python skills/celshorts/scripts/cel.py render skills/celshorts/assets/example/story.py --jobs 3
```

"The Bell Seller" is an 11.6 s test scene that shows the style. Stills take about a minute and the full render about two minutes on a laptop. The output goes to `skills/celshorts/assets/example/build/`.

## Other renderers

The default renderer is plain Python, with no GPU and no browser, and it is the tested path. The references also cover Remotion, HyperFrames and Blender through the same rules and the same finish pass. When you use one, give your agent its own skills too:

- Remotion: `npx skills add remotion-dev/skills`
- HyperFrames: `npx skills add heygen-com/hyperframes`
- Blender: a Blender Python (bpy) skill or MCP server

## What's inside

```
skills/celshorts/
  SKILL.md              the workflow, stage by stage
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
