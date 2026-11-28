---
inclusion: always
---
## Trail — repo context graph

This repo is indexed in `.trail/cache/`: small linked markdown nodes that explain each
system and carry exact file:line spans, kept in sync with the code through git.

For ANY task here — understanding how something works, finding where code lives,
or scoping a change — get context from the graph before grepping or opening
source files. Re-ask freely (it's cheap) and reuse literal identifiers you
already have (symbol, error string, file name) as the query. New to this repo?
Run `trail map` first — a token-budgeted orientation (dir clusters, hubs,
hotspots), no LLM, no key.

- Run `trail ask "<your question>" --source` → ranked nodes with the relevant
  code spans inlined (each hit's ≤8-line crux by default; `--full` for whole
  definitions when the crux isn't enough). Match the tool to the task shape:
  for understanding or editing, the top node IS the answer — cite its
  `covers:` file:line spans and edit straight from `--source`. For
  exhaustive tasks ("every occurrence / every caller of this pattern"), ranked
  results are top-N, not complete — run `trail grep "<literal>"` instead
  (exhaustive over indexed files, grouped by enclosing symbol), falling back
  to raw `grep -rn` only for unindexed files.
- `trail skeleton <file>` → every definition's signature + span, ~10× cheaper
  than reading the file; use it to skim an API surface.
- `trail callers <symbol>` gives precomputed, exact edges — who calls this.
  Add `--direction out` for what it calls, or `--depth N` to walk
  transitively for the full blast radius. For structural questions, skip
  ranking and use this directly.
- Or browse: `.trail/cache/INDEX.md` lists every node; follow the links.
- Monorepos and folders of multiple repos rank fairly across sub-projects —
  hits carry `[scope/]` labels naming which one they're from. Narrow with
  `trail ask "<task>" --in <scope>/` once you know where you're working.

If a returned span is truncated ("+N more lines"), open the file at that exact
range before finalizing. Only open source files when a node genuinely lacks a
needed detail, and then at the exact file:line the node points to — never
re-read whole files.

Markdown docs are not indexed as code. The skill's rules live in `skills/celshorts/SKILL.md`
and `skills/celshorts/references/*.md`, so `trail ask` will not find them: read those files
directly, and save code facts that only live in a doc as learnings with `trail note`.

After big code changes, refresh the graph with `trail build --dir .trail/cache`
(deterministic, no API key, $0). Always pass `--dir .trail/cache`. This repo adds its own
Kiro hooks in `.kiro/hooks/trail.json` (scripts in `.kiro/hooks/scripts/`): a background
rebuild at session start and when an agent turn ends (one build at a time), a short
reminder on every prompt, and a re-orient note after compaction.

In PowerShell call trail directly with plain double quotes and send stderr to null:
`trail ask "your question" --source 2>$null`. Never wrap it in `cmd /c` with backslash-escaped
quotes, which PowerShell does not understand: the command splits, prints nothing and exits 1.
If a trail call prints nothing, rerun it without the redirect to see why.

Learnings live in `.trail/learnings/` and are committed with the change they came from.
