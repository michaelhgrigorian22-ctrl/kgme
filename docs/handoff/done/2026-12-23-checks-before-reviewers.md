---
id: HANDOFF-0147
type: handoff
created: 2026-12-23T02:42:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-25T16:01:10-08:00
report: docs/audit/2026-12-25-checks-before-reviewers.md
depends_on: [HANDOFF-0144, HANDOFF-0145]
---

# Proposal 0147: the checks that go before a reviewer (applies ADR-041)

Built after 0145, which gives each command its own file, and before 0143 and 0146, so both are built under it.

## Why
158 past blocking findings were sorted on 2026-12-23 by one reader, from the audit tables. The counts below are from that sample, and none was replayed on the original diff.
- **22 needed only a check.** Seven of the checks below cover most of them.
- **67 needed a test nobody wrote,** and 39 of those fall into five situations that can be named in advance.
- **Two of the four wrong findings asked for docstrings.** The reviewer's prompt still tells it to, against ADR-034.

## What
1. **Acceptance runner.** It runs each command line of a handoff's acceptance test and records the result. A close is refused when a line has no result, a failed one, or no mark saying who judges it. (4 past findings)
2. **Unsafe calls.** Refused in changed Python: `shell=True`, a subprocess call with no timeout, an exit code nobody reads, `os.walk` with no `onerror`. An exception is a named entry in one list. (4)
3. **Outputs delivered.** A close is refused when a file under Outputs is missing or empty. (3)
4. **Tests tied to live state.** A test that opens the real config, ledger or a reader page is refused, unless listed. (3)
5. **Plan check.** A task whose acceptance command its level refuses, or that names a file neither existing nor in Outputs, fails the plan before any review. (2)
6. **An outcome names its intent.** The event validator refuses one without. (1)
7. **No comment and no docstring in added code,** as ADR-034 decision 6 asks, and the matching line leaves the reviewer's prompt.
8. **Tests by situation.** A diff that adds one of these brings a test with its marker: a write in several steps (fail between steps, then rerun), a parser (null, wrong type, duplicate, empty), a path from input (`..`, absolute, linked parent), a use of the current folder (a subfolder, a worktree), a ledger summary (the longest names).
9. **New tests fail on the old code.** The gate runs them against the base commit and refuses one that already passes, unless marked as a guard for existing behaviour.
10. **The count of ADR-041 §5.** Each review outcome carries the kind of change and whether it found something the checks had missed. `kgme review --kinds` prints the table. Nothing is exempt until the table says so.

Existing code that breaks a new rule is listed in the report and fixed there or excepted by name.

## Tests, red first
- For each of 1 to 9, one planted case refused and one clean case passed.
- A red check starts no reviewer.
- 19 clean reviews exempt nothing, 20 do, and one defect in the sample ends it.

## Outputs
- `kgme/checks/`, `kgme/commands/accept.py`, `kgme/gate.py`, `kgme/review_run.py`, `kgme/events.py`, `kgme/crew.py`
- `control/review/prompt.md`
- `tests/test_checks.py`, `tests/test_accept.py`, `tests/test_exempt.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. The report replays checks 2 to 6 on ten past diffs and says which fired.
