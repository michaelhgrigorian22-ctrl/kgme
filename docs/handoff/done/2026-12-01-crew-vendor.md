---
id: HANDOFF-0105
type: handoff
created: 2026-12-01T00:10:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-02T11:57:52-08:00
report: docs/audit/2026-11-30-crew-vendor.md
depends_on: [HANDOFF-0104]
---

# Proposal 0105: Crew workspaces and task trials see the vendored three.js

## Why
- **Every crew task's gate is now red.** The design merge of 2026-11-30 (`047e8f03ff2a`) brought `tests/test_design_precision.py` and `tests/test_design_station.py` into `main`. These tests need the gitignored `logs/scratch/vendor` folder (three.js 0.182.0).
- **HANDOFF-0104 gave that folder to the merge trial only.** Two sibling paths still run `make check` in a tree without it:
  - **The task workspace.** `run_create` adds a worktree and syncs it, but never gives it the vendor folder (`kgme/workspace.py:133-135`). The review gate runs `make check` there (`kgme/review_io.py:119-125`).
  - **The crew task trial.** `run_task_trial` runs `make check` in a temporary shared clone (`kgme/crew_io.py:404-439`).
- **The first casualty is HANDOFF-0079's crew run of 2026-11-30.** Its plan passed (AUDIT-0209). Its first task, `base-facts`, was built and green on its own suites (`43 passed`), but the review gate went red with 47 errors, all in `tests/test_design_*`. The builder stopped, correctly, because nothing in its Outputs could fix that. The task is quarantined as `handoff-0079-base-facts`.

## What
1. **The workspace gets its own copy.** In `kgme/workspace.py`, `run_create` copies main's vendor folder into `<worktree>/logs/scratch/vendor` after the worktree is added and before `uv sync`.
   - **Whether to copy:** the same rule as the merge trial, `read_vendor_link(main, where)` (`kgme/merge.py:82-97`). It is imported from `kgme.merge`, or moved to a small shared module if the import would cycle.
   - **A copy, not a symlink.** A builder runs in the workspace and can write there. Through a symlink, a write would land in main's folder. The merge trial's symlink stays, because no agent runs in that clone.
   - **When the rule returns `None`:** no folder, and the workspace is created as today.
   - The task's record (`task.json`) gains `"vendor": true` or `false`.
2. **The crew task trial links the folder.** In `kgme/crew_io.py`, `run_task_trial` links main's vendor folder into its clone the same way `run_trial` does (`kgme/merge.py:143-149`), after the merge and `core.hooksPath`, before `make check`.
   - Its result line starts with `vendor linked; ` when it linked, as the merge trial's does.

## Tests, red first
In `tests/test_workspace_vendor.py` and `tests/test_crew_vendor.py`, with fixture repositories built from the existing helpers in `tests/test_workspace.py` and `tests/test_crew_run.py`, which are not edited:
- **Workspace, present:** main has `logs/scratch/vendor/x`. The new workspace holds a real directory (not a symlink) at `logs/scratch/vendor`, with `x` byte-identical, and the record says `"vendor": true`.
- **Workspace, write isolation:** writing to the workspace's `logs/scratch/vendor/x` leaves main's `x` unchanged.
- **Workspace, absent:** main has no vendor folder. The workspace has none, and the record says `"vendor": false`.
- **Workspace, symlinked:** main's `logs/scratch/vendor` is a symlink to `docs/`. Nothing is copied, and main's `git status --porcelain` is byte-identical before and after.
- **Task trial, present:** a check that reads `logs/scratch/vendor/x` is green, and the line starts its result with `vendor linked`.
- **Task trial, absent:** the same check is red, and the line has no marker.
- **Task trial, isolation:** main's `logs/scratch/vendor/x` survives the trial's cleanup intact.

## Outputs
- `kgme/workspace.py`, `kgme/crew_io.py`, and `kgme/merge.py` only if `read_vendor_link` moves.
- `tests/test_workspace_vendor.py`, `tests/test_crew_vendor.py`.
- One report under `docs/audit/`, taking the next free AUDIT id when the task starts. It quotes the red and green runs of the tests above from the builder's own session. It lists the live acceptance steps below as Michou's and pending; it does not claim them.

## Michou's part
- Remove the quarantined task with `kgme workspace remove handoff-0079-base-facts`.
- After this lands, run the acceptance steps below.

## Acceptance test (live, in this order)
1. `make check` passes on `main`.
2. The conductor reruns `kgme crew --handoff HANDOFF-0079`. Every task's record says `"vendor": true`, and no review gate is red on `tests/test_design_*`.

## Reversibility
Revert the commit. The copies are ignored scratch inside workspaces, which go with `kgme workspace remove`.

## Longer term (not this handoff)
`make assets` (`Makefile:24-28`, ADR-020) inside every trial and workspace, instead of borrowing main's copy. This would retire all three borrowings at once.

## Decisions (ADR-023 scores)
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Copy into workspaces, symlink into trials, rather than one rule for both | 2 | 0.2 | 0.4 | no; an agent writes in a workspace, nothing writes in a trial |
| Run this before resuming 0079, rather than salvaging the quarantined `base-facts` branch by hand | 2 | 0.3 | 0.6 | no; listed; every later handoff needs the fix anyway |
| Run as one `kgme loop` task, not a crew run | 1 | 0.2 | 0.2 | no; crew's own task trial is one of the two broken paths |
| `from: claude-code`, because the schema's `from` values have no conductor | 1 | 0.3 | 0.3 | no |

## Needs from Michou
- Adopt: move this file to `docs/handoff/`, and set `from: michou` and `status: open`.
