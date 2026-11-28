---
title: Load one story per process
author: Basel
date: 2026-11-28
branch: main
id: l-bd5353c8
scope: repo
status: active
src: agent
touches:
  - skills/celshorts/scripts/celkit/render.py
  - tests/run.py
---

load_module in skills/celshorts/scripts/celkit/render.py puts the story folder on sys.path, and every story imports modules named world, cast and sets. Two stories in one process share those sys.modules entries, so the second gets the first one's cast. cel.py runs one story per process; tests/run.py runs the template project through subprocess for this reason.
