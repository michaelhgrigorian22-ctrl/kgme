---
id: HANDOFF-0178
type: handoff
created: 2026-12-30T20:15:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-30T21:38:14-07:00
report: docs/audit/2026-12-30-folder-check.md
depends_on: []
---

# Proposal 0178: KGME's folders are a list, and lint holds it

## Why
Michou asked more than once for KGME to stay at a few folders, and it grew two old copies beside `brain/` and `work/` all the same. `check_map` in `kgme/coherence.py` finds a folder the map lists and the disk lacks, never the reverse. On 2026-12-30 he said to build a check that fails when a folder he did not approve appears.

## What
1. **The list is in `kgme.toml`,** a new last section `[layout]`:
   - `home = ["brain", "work"]`: the folders allowed beside the main checkout, itself included.
   - `brain = [...]`: the top-level folders of the repository, the twelve of today: atlas, cockpit, control, docs, jobs, kgme, logs, memory, mods, roles, skills, tests. Hidden folders git tracks today are listed too.
2. **`kgme/layout.py`,** pure: given the allowed names and the found ones, a `blocking` finding `layout-folder` for each folder not listed. The message names the folder, says to move or remove it, and says that allowing it is an edit of `[layout]`, on Michou's word.
3. **`kgme/layout_read.py`** reads what is there:
   - In the repository: each top-level folder that git tracks, and each on disk that git does not ignore. An untracked hidden folder is not checked.
   - Beside it: only when the checkout is the main one, never from a workspace. Folders and links to folders count, files and hidden folders do not.
4. **`kgme lint` runs it** on the repository's own tree only, never on `--root` or a fixture's base. With no `[layout]` it finds nothing.

It reports only. It never moves or deletes a folder.

## Tests, red first
- A new folder in the repository, tracked, then untracked: blocking each time, and lint exits 1.
- A folder git ignores, and an untracked hidden one: no finding.
- A third folder beside the main checkout: blocking. The same lint from a workspace: no finding.
- A link to a folder beside it counts. A file does not.
- A listed folder that is absent: no finding.
- No `[layout]`: no finding.
- The real `kgme.toml` lists every top-level folder git tracks today.

## Outputs
- `kgme/layout.py`, `kgme/layout_read.py`, `kgme/commands/lint.py`, `kgme.toml`
- `tests/test_layout.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. On `main`, `kgme lint` names no folder. Judged by the conductor, after landing.

## Needs from Michou
His clean-up line before this lands: `design/` and `kgme/` still sit beside `brain/`, and this check would stop every commit while they do.
