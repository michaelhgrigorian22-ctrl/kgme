---
id: HANDOFF-0164
type: handoff
created: 2026-12-25T20:33:00-08:00
from: claude-code
to: claude-code
tier: 2
status: proposed
depends_on: [HANDOFF-0158]
---

# Proposal 0164: acceptance by command, tests that fail first, and earned skips

## Why
HANDOFF-0158 holds ten items. The conductor split it on 2026-12-25: items 1, 2, 3, 8, 9 and 10 are built there, so the checks run before every review tonight. Items 4 to 7 are here, unchanged, because `kgme land` closes a handoff when its first report lands.

## What
1. **`kgme accept <handoff>`** runs each command line of the acceptance test on a named tree, and records the result with that tree. A close is refused as items 1 and 3 of HANDOFF-0147 say. A judged line needs a recorded verdict. Handoffs created before this lands are not held to it.
2. **The seven outcomes with no intent** (AUDIT-0411) are given one, before the validator refuses any. A quarantine must always be able to record itself.
3. **New tests fail on the old code,** run in a scratch worktree of the base commit, never in the builder's.
4. **The count of ADR-041 §5:** each review outcome carries the kind of change and whether it found what the checks had missed. `kgme review --kinds` prints the table. Nothing is exempt until the table says so.

## Tests, red first
- A quarantine under the new validator is recorded.
- A new test that passes on the base commit: refused, unless marked as a guard.
- 19 clean reviews exempt nothing, 20 do, and one defect in the sample ends it.
- A close with a failed or missing acceptance command is refused; one on another tree does not count.

## Outputs
- `kgme/commands/accept.py`, `kgme/commands/review.py`, `kgme/events.py`, `kgme/crew.py`, `kgme/crew_io.py`, `kgme/land.py`, `kgme/review_run.py`, `kgme/checks/`
- `kgme/diff_lane.py`, `kgme/picker_io.py`, `kgme/streams.py`, `kgme/workspace.py`, `kgme/hooks/pre_tool_guard.py`
- `tests/test_accept.py`, `tests/test_exempt.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. One handoff closes through `kgme accept`. (judge: conductor)

## Needs from Michou
Nothing. It touches safety files, so it lands on two PASSes.
