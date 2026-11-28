---
title: Held prop offset and z
author: Basel
date: 2026-11-28
branch: main
id: l-5b32c84f
scope: repo
status: active
src: agent
touches:
  - skills/celshorts/scripts/celkit/render.py
  - skills/celshorts/assets/example/story.py
---

In prop_transform in skills/celshorts/scripts/celkit/render.py a held Prop's x and y are an offset from the hand anchor in the hand's frame (+y points toward the fingertips), and its z is compared with the part z values, so z 6.5 sits between arms (6) and hands (7) and tucks the prop behind the fingers. The example coin in skills/celshorts/assets/example/story.py uses offset (-20, 36) and z 6.5.
