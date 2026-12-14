---
id: AUDIT-0332
type: report
status: final
handoff: HANDOFF-0110
author: claude-code
source: inferred
sources: ["HANDOFF-0110", "ADR-016", "ADR-023", "ADR-034", "kgme/audit_ids.py", "kgme/review_run.py", "kgme/cli.py", "kgme/cli_parser.py", "tests/test_audit_ids.py", "skills/kgme-builder/SKILL.md", "skills/kgme-builder/lessons.md"]
tier: 2
created: 2026-12-03T05:50:00-08:00
period: 2026-12-03
---

# HANDOFF-0110: one allocator for AUDIT ids, and the builder's first lesson

Built on branch `crew/HANDOFF-0110/build`. This report carries the id AUDIT-0332, reserved for it by hand: the new command runs the main checkout's code, which lacks it until the merge.

## What was built
- **`kgme/audit_ids.py`, the allocator.** `write_reservation` takes `flock` on a lock file, reads the reservations in the ledger (`note` events, `job: audit`, `key: audit-id:AUDIT-NNNN`), the highest id in each audit folder (`review_io.read_next_audit_number`, kept as the folder scan), takes one more than the highest of them, appends one reservation note and releases the lock. `read_audit_folders` gives the main checkout's audit folder and `docs/audit/` of every worktree from `workspace.read_worktrees`; outside a git repository it gives the audit folder alone. `run_reserve(places)` puts the lock at `<scratch>/audit-id.lock`: the main checkout's `logs/scratch/`, or the test scratch under `--test-streams`, with the test ledger. A removed lock file is made again on the next call.
- **`kgme review` uses it.** `run_cycle` reserves the cycle's audit id through `audit_ids.run_reserve` where it scanned the folder before (`kgme/review_run.py`).
- **The builder's command.** `kgme review audit-id` (`kgme/cli_parser.py`, `kgme/cli.py`) reserves one id and prints it alone, exit 0. From a workspace, `uv run --frozen --project <main checkout> kgme review audit-id` already matches the loose rule and the sandbox exclusion `kgme review *`; no template changed.
- **The skill.** `skills/kgme-builder/lessons.md` holds exactly the two lessons of the handoff. `skills/kgme-builder/SKILL.md` step 2 names the command, and a Lessons section points at `lessons.md`.
- `kgme/review_io.py` is unchanged: `read_next_audit_number` stays as the folder scan the allocator reads.
- ADR-034: no comment and no docstring in the code added or changed.

## Tests, red first
`tests/test_audit_ids.py`, every test marked `blocking` (ADR-016).
- Red: `1 error in 0.43s` (`ImportError: cannot import name 'audit_ids' from 'kgme'`).
- Green: `14 passed in 2.02s`.

Covered: the pure next (empty sources give 1), the reservation note and the next id with no file written, a folder id above the reservations, a removed lock file, eight processes with 25 reservations each giving 200 distinct contiguous ids, a fixture worktree's AUDIT-0240 giving AUDIT-0241, a review cycle taking a reserved id and skipping one reserved between two cycles, the command from the main checkout and from a fixture workspace, the rendered loose level allowing the command and excluding it from the sandbox, two reports with one id giving one blocking `unique-id`, and the skill files.

## Files outside Outputs
None needed.

## Decisions (ADR-023)
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| The worktree floor scans `docs/audit/` of each worktree even under `--test-streams` | 1 | 0.1 | 0.1 | no |
| `kgme review audit-id` runs after the worktree refusal, as every review action does; the builder runs it with `--project <main checkout>` | 1 | 0.1 | 0.1 | no |
| The cycle's call to the allocator is a function-level import, as `run_arbiters` imports `loop` | 1 | 0.1 | 0.1 | no |

## Michou's part
Apply the two diffs below, then run `kgme skills install` if a skill is installed as a copy.

### `docs/readers/review-loop.md`
```diff
@@ ## The cycle
-3. **Findings land** in `docs/audit/AUDIT-NNNN-review-<handoff>-cycle-N.md`, cells escaped so the table parses back identically, the reviewer's text verbatim below. A ledger `outcome` closes the intent with the diff hash, the class counts, the audit id, and the open blocking ids, inline when they fit or in `state:<outcome id>:<n>` notes when they do not; the reviewer's JSON stream is the outcome's payload.
+3. **Findings land** in `docs/audit/AUDIT-NNNN-review-<handoff>-cycle-N.md`, cells escaped so the table parses back identically, the reviewer's text verbatim below. The id comes from the allocator (`kgme/audit_ids.py`, HANDOFF-0110): under `flock` on `logs/scratch/audit-id.lock` it takes one more than the highest of the `audit-id:` reservation notes in the ledger, the main checkout's `docs/audit/` and every worktree's `docs/audit/`, and appends its own reservation note. A ledger `outcome` closes the intent with the diff hash, the class counts, the audit id, and the open blocking ids, inline when they fit or in `state:<outcome id>:<n>` notes when they do not; the reviewer's JSON stream is the outcome's payload.
@@ ## The crew (HANDOFF-0048)
 - **The route (amendment 2).** ...the task's Outputs. `tests/test_loose_route.py` is the named case; nothing runs under `kgme loop` outside its tests until it is green.
+- **Report ids.** A builder's report takes its id from `uv run --frozen --project <main checkout> kgme review audit-id`, which reserves one id through the same allocator and prints it alone (HANDOFF-0110); never from a scan of its own tree.
```

### `docs/DEBT.md`
```diff
@@ ## Engine
-- **Review audit ids are taken from the main checkout only,** so they collide with reports written in a workspace (AUDIT-0176, 2026-11-23).
```
Cite the commit of `kgme/audit_ids.py` on `crew/HANDOFF-0110/build` when removing it.

## How to check it
`uv run --frozen pytest -q tests/test_audit_ids.py`
