---
id: HANDOFF-0138
type: handoff
created: 2026-12-14T23:56:00-08:00
from: claude-code
to: claude-code
tier: 2
status: abandoned
reason: "retired on 2026-12-18 with the move to the finance buildout"
depends_on: []
---

# Proposal 0138: a new workspace starts from main while its handoff has merged nothing

Drafted by the conductor from the night of 12-14. It stands alone and names no protected path, so a green build lands itself.

## Why
- **A handoff's integration branch keeps the base of its first workspace.** `read_integration_head` returns the branch when it exists and makes it from `main` only when it is new.
- **On 12-14 that left two built handoffs waiting on a pasted line.** The workspaces of HANDOFF-0128 and HANDOFF-0133 were cut at 71f5f7c, where two tests of main were red: four red gates, ledger gate notes from 22:40:51 to 22:55:51. HANDOFF-0137 fixed main at 23:36. A ruling of 23:05 ordered a rebuild in a fresh workspace cut from the green main. Create would have cut it at 71f5f7c again: both integration branches existed and held no commit of their own. Both lanes stopped at 23:47 on his fast-forward line (board card t_5968c76b).
- **The conductor has no route to a new base,** and should have none of its own: moving a branch is a git write. The fix belongs in the command that picks the base.

## What
1. **Create moves an integration branch that holds nothing of its own.** When the branch is an ancestor of `main`, differs from it, and no worktree has it checked out, create sets it to main's head, with the old value as the expected one, then cuts the task branch from it. A branch with a commit that main lacks is left as it is.
2. **Create says which happened,** in the line it prints and in the record: the base, and either the head it moved from or how many commits behind main the kept branch is.
3. **Not verified, for the build to read first:** a crew with two tasks open could see its integration head move under the first. The trial is read to compare trees before it skips a check; if it does not, the move is held back while the handoff has an open workspace of a crew run.

## Tests, red first
- Main gains a commit after a handoff's first workspace was made: a second create cuts from main's head and prints the move.
- The same with one commit on the integration branch that main lacks: the base is unchanged and the line says how far behind it is.
- Each test builds its own repository and settings in a temporary folder.

## Outputs
- `kgme/workspace.py`
- `tests/test_workspace.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. The red-first cases are quoted red, then green, in the report.

## Reversibility
Revert the merge. A moved branch only ever pointed at commits main already holds.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Create may move an integration branch that is an ancestor of main | 3 | 0.3 | 0.9 | no, listed |
| No command that fast-forwards a workspace holding staged work; that stays his line | 3 | 0.4 | 1.2 | no, listed |

## Needs from Michou
His go. Strike item 1 to keep create as it is; a rebuild then needs his branch rename each time.
