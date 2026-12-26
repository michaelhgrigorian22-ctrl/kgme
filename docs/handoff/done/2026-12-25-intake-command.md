---
id: HANDOFF-0154
type: handoff
created: 2026-12-25T15:45:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-25T16:43:19-08:00
report: docs/audit/2026-12-25-intake-command.md
depends_on: [HANDOFF-0145, HANDOFF-0146]
---

# Proposal 0154: the intake command, and the two faults to fix before real mail (second half of HANDOFF-0146)

## Why
The core of HANDOFF-0146 landed on 2026-12-25 after AUDIT-0414, and nothing can start it yet. That review left eight advisories. Two of them would hurt on the first day of real mail.

## What
1. **`kgme intake`** as one module under `kgme/commands/`: `read` fetches and sorts, `list` shows what waits, `file`, `ask` and `drop` record the conductor's choice, `release` lets a held mail through once. `--dry-run` reads and writes nothing. No subcommand sends mail.
2. **Text from outside cannot hang it (F3).** The 20,000 character limit applies before any pattern runs, and the two patterns the audit names run in time that grows with the length, not with its square.
3. **An outage costs no mail (F6).** A mail the extractor could not answer for is tried again on later runs, with a longer wait each time, and is never held for good for that reason. The lists show only what changed since the last run.
4. **A cleared scratch folder forgets nothing (F2).** What was asked, dropped or held is restored from the ledger, by message id and never by title.
5. **A note from mail says so (F1).** `kgme capture` takes a provenance, and a filed item is written as `source: fetched`. A capture of Michou's own words is written as it is today.
6. **The cheap model reads the mail (F7).** `[intake] model` has its own default on the cheap tier, and both missing keys are in the report's table.
7. **Reading and filing are two modules (F5),** as ADR-009 asks, each under 300 lines.
8. **The test that mail is never his yes (F4)** checks every form of import.

## Tests, red first
- A message of 1 MB of unclosed tags, and one of a long hyphenated run, each finish within a second.
- Ten failed runs, then one that answers: the mail is read, once.
- The scratch folder deleted between two runs: no item comes back, and none is filed twice under a new title.
- A released mail is read once and does not release its sender.
- A filed item carries `source: fetched`; a capture of his words still carries `stated`.
- With no mailbox set up, the command says what is missing and exits with no traceback.

## Outputs
- `kgme/commands/intake.py`, `kgme/intake.py`, `kgme/intake_io.py`, `kgme/intake_file.py`, `kgme/intake_extract.py`
- `kgme/capture.py`, `kgme/capture_io.py`
- `tests/test_intake.py`, `tests/test_intake_extract.py`, `tests/test_intake_command.py`, `tests/test_capture.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. `kgme intake list` on a machine with no mailbox prints what Michou still has to set up.

## Needs from Michou
What HANDOFF-0146 already names: the address, its login by his own hand, and the message for Instinct.
