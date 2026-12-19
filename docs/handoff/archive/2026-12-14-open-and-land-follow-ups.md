---
id: HANDOFF-0131
type: handoff
created: 2026-12-14T06:28:00-08:00
from: claude-code
to: claude-code
tier: 2
status: abandoned
reason: "retired on 2026-12-18 with the move to the finance buildout"
depends_on: [HANDOFF-0122]
---

# Proposal 0131: the follow-ups the review of handoff open and kgme land left open

Drafted by the conductor. Each item is an advisory of AUDIT-0369 (PASS, cycle 8) or AUDIT-0361 accepted for later, read at head 5970ccf and not run. It edits the approve and land modules, so it lands on his approval.

## Why
- **AUDIT-0361 F4.** A protected diff on a loose branch prints an approve line that `kgme approve` refuses, since approve takes only a crew integration head. His only route is a hand merge.
- **F32, F37.** A land call that raises, or a failed git call while workspaces are removed, leaves the land intent with no outcome. A listed worktree whose folder is gone stops every landing of its branch.
- **F33.** A crew that landed itself still ends on awaiting approval, and its task workspaces stay.
- **F36.** In a loop queue of several handoffs on one branch, one landing merges all and closes only the first.
- **F35.** One start record with an unknown model makes a unit unknown for good; the refusal does not name the record.
- **F38.** A workspace that holds only untracked files is removed with force.
- **F18, F28, F30.** Edges of the close repair and of the open's restore, each failing closed with no reason given.
- **F10.** One abbreviation length is tried for both blob ids of an index line.
- **F19, F26.** The land effects module is 410 lines and its test file 611, against about 300.
- **Not in a finding, not verified.** A loose builder's start names no unit, so land judges it by the model its workspace record got at creation.

## What
1. **`kgme approve --what code` takes a loose head that land proved and found protected,** and lands it.
2. **Every land intent gets an outcome.** A worktree whose folder is gone is skipped with one line.
3. **A crew that landed itself says landed** and removes its task workspaces.
4. **One landing closes every whole handoff its PASS outcomes cover.**
5. **The unknown-builder refusal names the start record.** A loose builder's start records its unit and model, and land reads it.
6. **A workspace with untracked files is kept and named.**
7. **The repair says why it refuses,** and a finished landing retires its note.
8. **Each blob id is tried at each length.**
9. **The close and the open's effects move to their own modules,** test fixtures to a tools module; each file ends under 300 lines.

## Tests, red first
- A proved, protected loose head: approve lands it; an unproved one is refused.
- A land call patched to raise under a crew: one error outcome, the crew's code unchanged.
- Two handoffs on one branch: both in the done folder after one landing.
- A workspace with one untracked file: kept and named.
- Every test builds its own repository, ledger and settings in a temporary folder.

## Outputs
- `kgme/approve.py`, `kgme/land.py`, `kgme/land_io.py`, `kgme/land_close.py`
- `kgme/handoff_open.py`, `kgme/handoff_open_io.py`, `kgme/cli.py`, `kgme/crew_io.py`, `kgme/loop.py`, `kgme/roles_run.py`
- `tests/test_land.py`, `tests/test_land_after.py`, `tests/test_handoff_open.py`, `tests/test_approve.py`, `tests/landtools.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. The red-first cases are quoted red, then green, in the report.
3. One protected loose branch lands by his `kgme approve` alone.

## Reversibility
One commit per item; item 9 moves code only.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Approve lands a proved, protected loose head | 4 | 0.3 | 1.2 | no, listed |
| One landing closes every handoff it covers | 3 | 0.3 | 0.9 | no, listed |
| A workspace with untracked files is kept | 2 | 0.3 | 0.6 | no, listed |

## Needs from Michou
Adoption after HANDOFF-0122 is merged. Strike item 1 to keep the hand merge as the only route.
