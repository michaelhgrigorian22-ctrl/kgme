---
id: HANDOFF-0103
type: handoff
created: 2026-11-30T10:45:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-11-30T11:04:18-08:00
report: docs/audit/AUDIT-0199-crew-review-fixes.md
depends_on: []
---

# Proposal 0103: Two crew fixes that stopped HANDOFF-0080

## Why
The second 0080 crew run (2026-11-30) built and integrated the code task and passed its own review (AUDIT-0192), then stopped at "integration not green". Two of the causes are bugs in the crew itself, not in 0080. Either one stops any handoff.

1. **A Claude builder can't read its own BLOCK.**
   - `kgme review` writes the audit to the main checkout's `docs/audit/` (`kgme/review_run.py:254-260`) and the findings bundle to the main checkout's scratch (`:429-432`). Then it prints one line, `BLOCK: <audit path>` (`:290`).
   - The adapter tells the builder exactly that: "its output is one line, PASS or BLOCK with the audit's path" (`kgme/adapters/claude.py:62-63`).
   - The builder works in its own worktree, and its level refuses reads outside it. 0080's report builder said so ("the session's guard refuses to read it") and stopped with no fix and no dispositions (loop run `01M8PSD4F99PCK6E2N1XWMNEGR`, AUDIT-0193).
   - A Codex builder is not affected, because the supervisor hands it the table (`kgme/crew_io.py:622`).
2. **The integration review sees `main`'s own new commits as deletions.**
   - The integration patch and its changed-path list are a two-dot diff from the current trunk to the integration head (`kgme/crew_io.py:876-878`).
   - When `main` moves during the run, which `kgme sync` ledger commits do routinely, every new commit on `main` shows up as being reverted.
   - AUDIT-0194 F1 blocked on "14 ledger events deleted", and the gate listed `logs/ledger/2026-11.jsonl` as a changed path. The integration branch never touched the ledger.

## What
1. **The BLOCK carries its findings.** On a BLOCK, after the existing verdict line, `kgme review` prints the audit's Findings table (the section `write_findings` already extracts), unchanged.
   - A PASS still prints its one line.
   - `kgme/adapters/claude.py`'s request text changes "its output is one line" to say that a BLOCK is followed by its findings table, which is the one to fix and to answer in the dispositions.
   - `skills/kgme-builder/SKILL.md` step 4 says the same.
2. **Integration diffs from the merge base.** The integration patch and `state["diff"]` use `git merge-base <trunk> <head>` as the base, not the trunk tip. Commits that landed on `main` during the run are therefore not in the reviewed diff.
   - Nothing else about integration changes.
   - Whether the integration head still merges cleanly onto the moved trunk stays the approval's question, as today.

## Tests, red first
- **`tests/test_review*.py`:** a fixture BLOCK cycle's stdout holds the verdict line followed by every row of the audit's findings table. A PASS cycle's stdout is exactly one line.
- **`tests/test_crew*.py`:**
  - In a fixture repository, `main` gains a commit touching a path the integration branch never touches. The integration patch, and the changed paths the screen shows, do not contain that path.
  - The same test with no trunk movement gives the same patch as today.
- **The adapter test:** the adapter's request text no longer says the output is one line, and it names the findings table.

## Outputs
- `kgme/review_run.py` and `kgme/crew_io.py`.
- `kgme/adapters/claude.py` and `skills/kgme-builder/SKILL.md`.
- Tests under `tests/test_review*.py`, `tests/test_crew*.py` and `tests/test_adapter*.py`.
- One report under `docs/audit/`, taking the next free AUDIT id when the task starts.

## How it is built
Attended, not by `kgme crew`, because the crew carries both bugs. Michou opens Claude Code in the brain checkout and points it at this handoff, as `CLAUDE.md` describes.

## Michou's part
- Adopt this handoff and point Claude Code at it.
- Merge to `main` is the approval.

## Acceptance test
1. `make check` passes on `main`.
2. The new tests are red before the change and green after it. The report quotes both runs.
3. The next crew run whose task review blocks shows the findings table in the builder's transcript (builder-0.jsonl under the run's folder in logs/scratch/loop). That is a live check, and the report names it as pending.

## Reversibility
Revert the commit.

## Decisions (ADR-023 scores)
| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Print the findings table to stdout, rather than copy the audit into the workspace or widen the builder's read roots | 2 | 0.2 | 0.4 | no; stdout is what the builder already reads, so no new files and no wider permissions |
| Merge-base diff for the integration review rather than rebase the integration branch onto the moved trunk | 2 | 0.3 | 0.6 | no; listed |
| Build attended rather than by crew | 2 | 0.3 | 0.6 | no; listed; the crew would hit its own bugs |
| `from: claude-code`, because the schema's `from` values have no conductor | 1 | 0.3 | 0.3 | no |

## Needs from Michou
- Adopt: move this file to `docs/handoff/`, and set `from: michou` and `status: open`.
