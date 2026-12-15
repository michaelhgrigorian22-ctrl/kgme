---
id: HANDOFF-0104
type: handoff
created: 2026-11-30T10:45:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-13T22:32:22-08:00
report: docs/audit/2026-12-13-merge-trial-vendor.md
depends_on: [HANDOFF-0103]
---

# Proposal 0104: The design merge trial sees the vendored three.js (supersedes HANDOFF-0080)

## Why
- **The cause is unchanged from HANDOFF-0080:**
  - `kgme merge design` refuses the 8 design commits with 47 fixture setup errors;
  - the cause is that the trial clone never has the gitignored `logs/scratch/vendor` folder, which holds three.js 0.182.0 (`kgme/merge.py:91-94`);
  - the vendor folder is now in place in the brain checkout, version 0.182.0, checked on 2026-11-29.
- **0080's crew run (2026-11-30) found three real defects in its own design:**
  - **AUDIT-0194 F2:** `is_dir()` follows symlinks. So if main's `logs/scratch/vendor` were itself a link into a tracked folder, the trial could write into tracked files.
  - **AUDIT-0194 F4:** the `vendor linked` marker reaches only outcomes that carry `result`. A green trial that waits on a busy checkout drops it (`kgme/merge.py:347-350`, and `:368` for "not landed").
  - **AUDIT-0193 F1:** 0080's acceptance step 3 is impossible in that order. Once design lands, `kgme merge design` says "nothing to do" (`kgme/merge.py:273-275`), so the old 47-error failure can no longer be reproduced.
- **The run's other blockers were crew bugs, fixed by HANDOFF-0103, which runs first.** These were 0194 F1 (ledger "deletions") and F3 plus 0193 (the report builder couldn't read its review).

## What
1. **In `kgme/merge.py`, the trial borrows main's vendor folder.**
   - **Where:** in `run_trial`, after the clone is checked out and its `core.hooksPath` is set, and before the check runs.
   - **When to link:** an effect, `read_vendor_link(main, where)` (the ADR-015 effect prefix, AUDIT-0194 F5), decides whether to link. It returns the link to make only when all of these hold:
     - `<main>/logs/scratch/vendor` is a real directory, not a symlink;
     - its resolved path is inside `<main>/logs/scratch/`;
     - the trial's `logs/scratch/vendor` does not exist yet.
   - **Otherwise:** it returns `None` and the trial runs as today.
   - **The link:** the effect creates `<trial>/logs/scratch` and symlinks `<trial>/logs/scratch/vendor` to the resolved directory.
2. **Every outcome after a linked trial says so.** `vendor linked; ` goes at the start of the trial's result. Every outcome line that `run_attempt` writes after a linked trial carries it:
   - red;
   - green and landed;
   - green but outside the lanes;
   - green but waiting;
   - green but not landed.
   The dry-run line carries it too. The marker sits early enough in the line that the ledger's summary clip (`events.MAX_SUMMARY_CHARS`) cannot cut it.

## Tests, red first, in `tests/test_merge_vendor.py`
The fixture repository builder is imported from `tests/test_merge.py`, which itself is not edited. The cases:
- **Present:** main has the vendor folder, so a check that reads `logs/scratch/vendor/x` lands, and the outcome contains `vendor linked`.
- **Absent:** the trial is red, main is untouched, and the outcome does not contain `vendor linked`.
- **Symlinked vendor:** main's `logs/scratch/vendor` is a symlink to a tracked folder (`docs/`). The trial makes no link, the outcome has no marker, and the tracked files and `git status --porcelain` in main are byte-identical before and after.
- **Waiting:** with the folder present and a file staged in main, a green trial writes a waiting outcome that contains `vendor linked`.
- **Long failure:** a check fails with a line over 1,000 characters. The persisted summary contains `vendor linked` and is at most `events.MAX_SUMMARY_CHARS` long.
- **Isolation:** main's `git status --porcelain` is byte-identical before and after a trial. Main's `logs/scratch/vendor/x` survives the trial's cleanup with its content intact.

## Outputs
- `kgme/merge.py` and `tests/test_merge_vendor.py`.
- One report under `docs/audit/`, taking the next free AUDIT id when the task starts. The report quotes the red and green runs of the tests above. It lists the live acceptance steps below as Michou's and pending; it does not claim them.

## Michou's part
- Archive HANDOFF-0080: set `status: superseded` and move it to `docs/handoff/archive/`.
- Remove the leftover workspace with `kgme workspace remove handoff-0080-report`.
- After it lands, run the acceptance steps below.

## Acceptance test (live, in this order)
1. `make check` passes on `main`.
2. Rename `logs/scratch/vendor` to vendor.off in the same folder, then run `kgme merge design --dry-run`. The trial is red with the 47 setup errors, and the line has no `vendor linked`. Rename the folder back.
3. Run `kgme merge design --dry-run`. The trial is green, and the line starts its result with `vendor linked`.
4. Run `kgme merge design`. It lands the design commits, and the ledger outcome contains `vendor linked`.

## Reversibility
Revert the commit. The vendor folder is ignored scratch.

## Longer term (not this handoff)
`make assets` (`Makefile:24-28`, ADR-020) inside the trial, instead of borrowing main's copy. This is unchanged from 0080.

## Decisions (ADR-023 scores)
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Refuse a vendor path that is itself a symlink or resolves outside `logs/scratch/`, rather than reject only links into tracked paths | 2 | 0.2 | 0.4 | no; one rule is simpler to test, and a real vendor folder is never a link |
| Supersede 0080 with a full handoff, rather than add a fix on top of the quarantined integration branch | 2 | 0.3 | 0.6 | no; listed; the branch never reached `main`, and a rebuild costs about $2 to $4 |
| Run after HANDOFF-0103 | 2 | 0.2 | 0.4 | no |
| `from: claude-code`, because the schema's `from` values have no conductor | 1 | 0.3 | 0.3 | no |

## Needs from Michou
- Adopt: move this file to `docs/handoff/`, and set `from: michou` and `status: open`.
- Archive 0080 as superseded.
