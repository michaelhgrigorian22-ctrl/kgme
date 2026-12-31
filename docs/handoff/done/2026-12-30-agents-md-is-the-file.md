---
id: HANDOFF-0179
type: handoff
created: 2026-12-30T20:15:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-30T21:50:40-07:00
report: docs/audit/2026-12-30-agents-md-is-the-file.md
depends_on: []
---

# Proposal 0179: `AGENTS.md` is the file, `CLAUDE.md` the link

## Why
Michou, 2026-12-30: agent instructions go in `AGENTS.md` only, so that they hold across models and providers. Today `CLAUDE.md` is the file and `AGENTS.md` the link. Turning them round by hand would break every `loose` run: `read_committed` in `kgme/session_read.py` uses `git show HEAD:CLAUDE.md`, and for a link git prints the target's name. A builder would carry the one line `AGENTS.md` as its whole constitution, and nothing would fail.

## What
This build makes the code right under both layouts. The swap itself is a separate step.

1. **`kgme/constitution.py`** answers which of the two is the regular file, in a commit (by the mode in `git ls-tree`) and on disk. Neither, or both regular with different text, is a `ValueError`. It never returns a link's target as text.
2. **Every reader of the text uses it:** `read_committed_claude_md` in `kgme/session_read.py`, and `read_coherence_inputs` and `LIVE_SINGLE` in `kgme/vault.py`. The record's `carried` and the findings of `kgme/coherence.py` name the regular file. No document is checked twice.
3. **`AGENTS.md` joins `human_paths`** in `kgme.toml`, so the guard protects it under its own name.
4. **`check_map`'s neighbour, a new check in `kgme/coherence.py`:** once `AGENTS.md` is regular, `CLAUDE.md` is a link to it or absent, and any other tracked `CLAUDE.md` that is a regular file is `blocking`. Before the swap it finds nothing.
5. **What a builder is told** says `AGENTS.md`: the prompts in `kgme/loop.py` and `kgme/adapters/claude.py`, and the refusal in `read_handoff`.

Not here: the swap, `.claude/settings.json`, the text of the constitution, and the shorter boot file of HANDOFF-0149.

## Tests, red first
- A checkout under each layout: a `loose` run carries the same full text, byte for byte. Under the new layout, today's code carries nine characters: see that fail first.
- `carried` names the regular file under each.
- Neither file, and two regular files that differ: refused, with the reason.
- An edit of `AGENTS.md` by a builder whose Outputs do not name it is refused, under each layout.
- After the swap, a regular `CLAUDE.md` at the root or in a subfolder is blocking. Before it, nothing.
- `check_map` and the path checks give the same findings under each layout.

## Outputs
- `kgme/constitution.py`, `kgme/session_read.py`, `kgme/vault.py`, `kgme/coherence.py`, `kgme/loop.py`, `kgme/adapters/claude.py`, `kgme.toml`
- `tests/test_constitution.py`, `tests/fixtures/config.toml`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes with today's layout.
2. The report names every other place in `kgme/`, `tests/`, `control/` and `.claude/` that would break or go stale after the swap, with its line.
3. After the swap, one real builder run records `AGENTS.md` as carried, at its full size. Judged by the conductor.

## Needs from Michou
Nothing to build it. The swap touches protected files on `main`, so it is one line he runs, tried first on a copy.
