---
id: AUDIT-0505
type: report
status: final
handoff: HANDOFF-0178
author: claude-code
source: inferred
sources: ["HANDOFF-0178", "kgme/layout.py", "kgme/layout_read.py", "kgme/commands/lint.py", "tests/test_layout.py"]
tier: 2
created: 2026-12-30T21:45:00-07:00
period: 2026-12-30
---

# HANDOFF-0178: KGME's folders are a list, and lint holds it

`kgme lint` now blocks on a folder that is not in `[layout]` of `kgme.toml`, inside the repository and beside the main checkout. Acceptance item 2 is pending: it is the conductor's, after landing.

## What changed
- **`kgme.toml`** has a new last section `[layout]`: `home` with two folders, `brain` with the twelve of the handoff and the three hidden ones git tracks (`.agents`, `.claude`, `.obsidian`).
- **`kgme/layout.py`** is pure: allowed names and found names in, `layout-folder` findings out.
- **`kgme/layout_read.py`** reads what git tracks, what is on disk and not ignored, and what sits beside the main checkout. It writes, moves and deletes nothing.
- **`kgme/commands/lint.py`** calls it last, after the roles.

## Decisions
- **A clone under another name is not judged by its neighbours.** The merge and crew trials run `make check` in a clone at a temporary `trial` folder. Git sees such a clone as a main checkout of its own, so read literally the rule would block every landing on the name `trial`. What sits beside a checkout is therefore read only when the checkout's own name is in `home`. Its inside is checked everywhere.
- **"The repository's own tree" is the checkout whose code runs** (`paths.root()`). A `--base` elsewhere is a fixture's. `CLAUDE.md` plays no part, so HANDOFF-0179 does not touch this.
- **Tracked wins over ignored and over absent.** A tracked folder that is hidden, ignored or gone from the disk is still in the commit, so it counts.
- **If git cannot answer, lint exits 2** and says so, as it does for the dates of the skills.
- **The test of the real file imports `LIVE` from `tests/test_live_config.py`,** because `tests/test_config_scan.py` lets only that module name the real file and the handoff puts this test in `tests/test_layout.py`.

## Tests
`tests/test_layout.py` has ten tests: one for each line of the handoff's list, and three more for tracked folders that are hidden, ignored or absent, for a trial clone, and for `--root` and `--base`. Every repository is a temporary one, except in the test of the real file, which only reads.

Seen red before the code, each on the missing finding or the missing section:
- the new folder, untracked and tracked
- the tracked folder that is hidden, ignored or off the disk
- the third folder beside the main checkout, and the workspace
- the link beside it
- the trial clone, on its inside
- `--root` and `--base`, on the control case
- the real `kgme.toml`

The three that expect no finding were green before and after: ignored and untracked hidden folders, an absent listed folder, no `[layout]`.

In the builder's sandbox the new tests and the existing ones of lint, coherence, caps, roles and the live file pass, 140 in all. `ruff` and `kgme lint` were refused there; the gate of the review runs both.

## Known limits
- **It blocks every commit on `main` while `design/` and `kgme/` sit beside `brain/`.** Michou's own line removes them before this lands.
- **If `brain/` itself is renamed,** what sits beside it is no longer checked until `home` has the new name.
- **An empty or leftover untracked folder counts,** even one that holds only ignored files, since git does not ignore the folder itself.
- **A link beside it that points to nothing** is not a folder and is not found.
- **Only the top level is checked,** in both places.

## How to check it
`uv run --frozen pytest -q tests/test_layout.py`
