---
id: HANDOFF-0080
type: handoff
created: 2026-11-27T14:35:00-08:00
from: claude-code
to: claude-code
tier: 2
status: proposed
depends_on: []
---

# Proposal 0080: The design merge trial sees the vendored three.js

## Why
- **`kgme merge design` has refused the same 8 design commits all day** (design head `30754692c0d3`). Every trial on main `e7a43d5ca8e0`, `4b2356f272ef` and `5dd51b43007d` ends the same way: "1113 passed, 1 skipped, 51 deselected, 47 errors" (`logs/scratch/merge/trial-d1610c9ca734.log:1898`, read by a read-only subagent on 2026-11-27).
- **All 47 errors are fixture setup errors, and they share one cause.** The errors split across two fixtures:
  - 36 errors come from `tests/test_design_precision.py` (`projected_columns`), which on design loads three.js from `logs/scratch/vendor/package` and fails when it is missing (design `tests/test_design_precision.py:345-347`, `:459-472`).
  - 11 errors come from design's new `tests/test_design_station.py` (`observed_station`), which asserts that `logs/scratch/vendor/package/package.json` exists at version 0.182.0 (`:761-765`).
- **The package is never in the trial.** `logs/scratch/` is gitignored, and the trial is a fresh `git clone --shared --no-checkout` into a temporary folder (`kgme/merge.py:91-94`), so no ignored file comes along. The design worktree has the package locally at `~/Projects/KGME/design/logs/scratch/vendor/package/`, so design is green on its own. The brain checkout has no `logs/scratch/vendor` at all.
- **The cause in STATUS is stale.** STATUS "Next" item 4 still names `mods/kgme-cockpit: hooks or calls its handoff did not name: ui.render`. That error appears only in older trial logs (`trial-315b115ec66f.log:253`). The current logs report "kgme mods: 2 mod folders, 0 blocking".

## What
1. **In `kgme/merge.py`, give the trial the main checkout's vendored assets.** After the clone is checked out and before `make check` runs (around `:117`): if `<main>/logs/scratch/vendor` is a directory, symlink it to `<trial>/logs/scratch/vendor`. Nothing else in the trial changes. If the folder is absent, the trial runs as it does today and fails visibly, which is the right result for a gate. Add one ledger-visible line to the trial's outcome summary when the link was made (`vendor linked`), so a reader can tell the two cases apart.
2. **Tests, written red first, in `tests/test_merge*.py`:**
   - a trial against a fixture repository whose check needs `logs/scratch/vendor/x` passes when the main checkout has it;
   - the same trial fails, as today, when the main checkout does not have it;
   - the link never makes a path under the trial writable back into the main checkout's tracked tree. The link target is under `logs/scratch/`, which is ignored, and the test asserts that `git status` in main is unchanged after a trial.

## Outputs
- `kgme/merge.py` and `tests/test_merge*.py`.
- One report under `docs/audit/`, taking the next free AUDIT id when the task starts.

## Michou's part
- **Approve the dependency.** It is three.js 0.182.0, the copy the design worktree already uses, and it is already gitignored. Put it at `~/Projects/KGME/brain/logs/scratch/vendor/package/`. Copying it from the design worktree is the cheapest way:

      cp -R ~/Projects/KGME/design/logs/scratch/vendor ~/Projects/KGME/brain/logs/scratch/vendor

  Then check that `~/Projects/KGME/brain/logs/scratch/vendor/package/package.json` says `"version": "0.182.0"`.
- Keep Google Chrome at `/Applications/Google Chrome.app`, which design's station fixture asserts (`tests/test_design_station.py:763`). It is present today.
- After it lands, run `kgme merge design`.

## Acceptance test
1. `make check` passes on main.
2. With the vendor folder in place, `kgme merge design` lands the design commits, and the trial summary says `vendor linked`.
3. With the vendor folder renamed away, a trial fails with the same 47 setup errors as today. Rename the folder back afterwards.

## Reversibility
Revert the commit. The vendor folder is ignored scratch, so delete it at will.

## Longer term (not this handoff)
Fetch the package the way the Makefile intends, with `make assets` (`Makefile:24-28`, ADR-020): a pinned URL and sha256 into a gitignored folder. The trial would then run `make assets` itself instead of borrowing main's copy. The station README (`docs/design/cockpit-v0/station/README.md:7`) already points at HANDOFF-0044 for vendoring.

## Decisions (ADR-023 scores)
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Link main's ignored vendor folder into the trial, rather than skip the 47 tests on design when the package is missing (skipping would weaken the gate silently) | 2 | 0.4 | 0.8 | no; listed |
| A symlink, not a copy (no copy step, and the folder is never written) | 1 | 0.1 | 0.1 | no |
| Copy the package from the design worktree, rather than fetch it now | 1 | 0.2 | 0.2 | no |
| `from: claude-code`, because the schema's `from` values have no conductor | 1 | 0.3 | 0.3 | no |

## Needs from Michou
- Adoption: move this file to `docs/handoff/`, and set `from: michou` and `status: open`.
- Approve three.js 0.182.0 and copy it into place, as above.
- Approve the STATUS fix: "Next" item 4's cause becomes "the trial clone lacks `logs/scratch/vendor` (three.js 0.182.0), which design's tests now need; HANDOFF-0080".
