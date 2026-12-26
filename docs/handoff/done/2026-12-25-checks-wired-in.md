---
id: HANDOFF-0158
type: handoff
created: 2026-12-25T17:10:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-25T21:45:18-08:00
report: docs/audit/2026-12-25-checks-wired-in.md
depends_on: [HANDOFF-0147, HANDOFF-0148, HANDOFF-0155, HANDOFF-0157]
---

# Proposal 0158: the checks run before every review (second half of HANDOFF-0147)

## Why
Part one of HANDOFF-0147 landed on 2026-12-25 (AUDIT-0426) and nothing calls it. On 14 past diffs, checks 2, 3, 4 and 6 fired 24 times with no false alarm by their own rule. Check 5, the plan check, fired 19 times and was wrong every time, on handoff text standing in for plans. It waits for HANDOFF-0148, 0155 and 0157, which change the same files.

## What
1. **Before a reviewer starts,** checks 2, 4, 6, 7 and 8 run on the diff. A finding prints its file, line and reason, and no reviewer starts. No model is called.
2. **Only what the diff touches is refused.** The 238 unsafe calls and 2,191 comments already in the code stay listed in AUDIT-0411.
3. **The plan check only warns.** It prints its findings beside the plan and refuses nothing. The report gives its count on real plans, and the conductor decides then.
4. **`kgme accept <handoff>`** runs each command line of the acceptance test on a named tree, and records the result with that tree. A close is refused as items 1 and 3 of HANDOFF-0147 say. A judged line needs a recorded verdict. Handoffs created before this lands are not held to it.
5. **The seven outcomes with no intent** (AUDIT-0411) are given one, before the validator refuses any. A quarantine must always be able to record itself.
6. **New tests fail on the old code** (item 9 of HANDOFF-0147), run in a scratch worktree of the base commit, never in the builder's.
7. **The count of ADR-041 §5** (item 10): each review outcome carries the kind of change and whether it found what the checks had missed. `kgme review --kinds` prints the table. Nothing is exempt until the table says so.
8. **The reviewer's prompt** stops asking for docstrings (ADR-034 §6).
9. **Two leftovers of part one:** the `situation` marker is registered, and `gzip.open` and its like are not read as writes.
10. **The code that decides green is safety code:** `kgme/gate.py`, `kgme/gate_run.py`, `kgme/review_run.py`, `kgme/review_io.py`, `kgme/checks/` and the `Makefile` join the paths that need two PASSes.

## Tests, red first
- A diff with `shell=True`: refused, and the reviewer stub was never started. A clean diff: the reviewer starts.
- A check that itself crashes refuses the review and says which check; it is never read as clean.
- An old unsafe call on a line the diff leaves alone: not refused.
- A plan finding: printed, and the crew goes on.
- A quarantine under the new validator is recorded.
- A new test that passes on the base commit: refused, unless marked as a guard.
- 19 clean reviews exempt nothing, 20 do, and one defect in the sample ends it.
- A branch that touches `kgme/gate.py` with one PASS: `kgme land` refuses it.

## Outputs
- `kgme/checks/`, `kgme/commands/accept.py`, `kgme/commands/review.py`, `kgme/gate.py`, `kgme/review_run.py`, `kgme/events.py`, `kgme/crew.py`, `kgme/crew_io.py`, `kgme/land.py`
- `kgme/diff_lane.py`, `kgme/picker_io.py`, `kgme/streams.py`, `kgme/workspace.py`, `kgme/hooks/pre_tool_guard.py`
- `control/review/prompt.md`, `pyproject.toml`
- `tests/test_checks.py`, `tests/test_accept.py`, `tests/test_exempt.py`, `tests/test_checks_wired.py`, `tests/test_land_two.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. The next three builder tasks go through it, and the report says what fired and what was a false alarm. (judge: conductor)

## Needs from Michou
Nothing. It touches safety files, so it lands on two PASSes.
