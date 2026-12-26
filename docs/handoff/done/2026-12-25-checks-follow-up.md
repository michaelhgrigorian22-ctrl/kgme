---
id: HANDOFF-0166
type: handoff
created: 2026-12-25T22:15:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-25T23:42:47-08:00
report: docs/audit/2026-12-25-checks-follow-up.md
depends_on: [HANDOFF-0158]
---

# Proposal 0166: the comment check refuses, plans are not patches, and two unreliable tests

## Why
HANDOFF-0158 left three things on 2026-12-25. The comment check only warns, by a ruling of the arbiter pair that asks for this follow-up. Both reviewers found that a crew plan is read as a patch, so a plan that shows a diff in an example is refused (AUDIT-0459 and AUDIT-0461, F9). And two tests went red once that day and green on the next run, each costing a gate.

## What
1. **The comment check refuses.** A comment or docstring that the same diff removes elsewhere, word for word, is a moved line and only warns. The toy builders in the tests stop writing files that hold only a comment. Then the check leaves `ADVISORY`.
2. **A plan is not a patch.** The diff checks skip a plan review. The integration review keeps them, and a refusal there leaves a `gate:` note marked `scope=checks`, as a task's does.
3. **The toy crew approval test** reads the last approval in a ledger that other gates may write to. It finds its approval by its key. Any other test with the same pattern gets the same fix.
4. **The interrupt test in `tests/test_width.py`:** find the cause. If the cause is time alone, make the test wait on an event and not on a clock. A test is never skipped, loosened or retried.

## Tests, red first
- A diff that adds a new comment: refused. One that moves a docstring between files: warned. One that moves it and changes a word: refused.
- A plan with `@@ `, `--- ` and `+++ ` lines in a fenced example reaches the reviewer.
- An integration diff the checks refuse leaves its note.
- An approval written by another run after the test's own does not turn the test red.

## Outputs
- `kgme/checks/`, `kgme/crew_io.py`, `kgme/review_run.py`
- `tests/test_checks.py`, `tests/test_checks_wired.py`, `tests/test_checks_moved.py`
- `tests/test_crew_run.py`, `tests/test_crew_resume.py`, `tests/test_width.py`, `tests/test_crew_integration_diff.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. The comment check over the last thirty merges gives no false alarm that refuses. (judge: conductor)

## Needs from Michou
Nothing. It touches safety files, so it lands on two PASSes.
