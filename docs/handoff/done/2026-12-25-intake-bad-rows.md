---
id: HANDOFF-0167
type: handoff
created: 2026-12-25T23:20:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-26T02:29:19-08:00
report: docs/audit/2026-12-25-intake-bad-rows.md
depends_on: [HANDOFF-0154, HANDOFF-0165]
---

# Proposal 0167: intake survives a bad row and a long subject

The first real task of the cheap lane. A strong model writes and commits the tests, a cheap model writes the code, a strong model reviews it.

## Why
AUDIT-0430 left two advisories on the mail intake. F2: one ledger row of an unexpected shape stops every `kgme intake` command for good, because the ledger is never edited. F3: the subject line of a mail reaches the header parser with no limit on its length. Both should be closed before real mail comes in.

## What

### 1. A long subject is refused before it is parsed
In `kgme/intake.py`:
- Add the constant `MAX_SUBJECT = 2_000` under `MAX_PART_HEADER`.
- In `check_shape`, find the longest line that starts with `subject:` in the head of the message only, which is everything before the first blank line. Folded lines are already joined there. If it is longer than `MAX_SUBJECT`, raise the same `ValueError` with the same text as today.
- A body line that starts with `subject:` is not limited.

### 2. A row that does not parse is skipped and counted
In `kgme/intake_extract.py`:
- `item_from_note` raises `ValueError` when the summary has fewer than five parts, when the route is not one of `drop`, `ask`, `remind`, `prepare`, or when the due part is neither `-` nor a date or time that `date.fromisoformat` or `datetime.fromisoformat` reads.

In `kgme/intake_file.py`:
- `restore_notes` skips an item note whose `item_from_note` raises `ValueError`, and returns how many it skipped.
- `restore_choices` skips a choice whose summary has fewer than two words, or whose second word is not a key of `STATUSES`, and returns how many it skipped. The item stays as it was.
- `restore` puts the sum in `state["skipped"]`, computed again on every call, and reads `last_run` with an empty default.
- `list_lines` ends with one line when the sum is not zero: `skipped: 2 ledger rows that do not parse`, or `skipped: 1 ledger row that does not parse`. It reads `skipped` with a default of zero.

Nothing else changes. No row is written, changed or removed in the ledger.

## Tests, red first
In `tests/test_intake_rows.py`, written by the strong model:
- A subject over the limit, on one line and folded over many: refused. One at the limit: read. A long body line that starts with `subject:`: read.
- An item note with four parts, with an unknown route, and with a due that is no date: skipped, counted, and the good rows beside it restored.
- A choice with one word and one with an unknown route: skipped, counted, and the item still pending.
- A state with no `last_run` and no `skipped`: read.
- The line in the list, for none, one and two.

## Outputs
- `kgme/intake.py`, `kgme/intake_extract.py`, `kgme/intake_file.py`
- `tests/test_intake_rows.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. `kgme session work --table` shows the run and its verdict. (judge: conductor)

## Needs from Michou
Nothing.
