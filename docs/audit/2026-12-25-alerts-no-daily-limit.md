---
id: AUDIT-0432
type: report
status: final
handoff: HANDOFF-0156
author: claude-code
source: inferred
sources: ["HANDOFF-0156", "ADR-044", "ADR-043", "ADR-034", "AUDIT-0428", "kgme/alert.py", "kgme/alert_io.py", "tests/test_alert.py"]
tier: 2
created: 2026-12-25T17:30:00-08:00
period: 2026-12-25
---

# HANDOFF-0156: alerts have no daily limit

`kgme alert` now sends as many alerts in a day as there are different problems. It is tested against stubs only. **No real alert was sent.** The dry run on `main` is pending.

## What changed
- **The daily count is gone:** the limit, the Pacific day it was counted by, its refusal, and every "left today" in the output and the dry run.
- **The currency check reads the text as typed too.** The rupee sign U+20A8 and the rial sign U+FDFC turn into plain letters when normalised, so they used to pass. They are now refused (AUDIT-0428 F1).

## What stays the same
- The fixed recipient, the lock, the other text rules and the single Telegram try when the email fails.
- One delivered alert per problem, ever.
- A problem whose send has no recorded result stays refused.

**A failed problem can now be tried again without end.** Each try is one email attempt and one Telegram attempt, and all of them are in the ledger. Nothing in the command slows down an agent that keeps retrying.

## What was checked
- **Red first:** 7 tests failed on the old code, for the count or the two signs. All 90 tests in the file pass now.
- **The old test of the fourth alert** now sends ten different problems in one day and expects ten emails.
- **A failed problem** is tried five times in one day, then delivered, then refused.
- **The two-process test is unchanged:** two processes with one problem send once.
- **Not checked:** Gmail, the Keychain and hermes. This session has no access to them.

## Pending, for the conductor
After landing, on `main`, with a problem name not used before:

`uv run --frozen kgme alert --dry-run --problem no-limit-check --stuck "This is a dry run" --answer-in "KGME conductor"`

It should print the message, then `Dry run, nothing sent.`, with no daily count, and exit 0.

## Left alone
- AUDIT-0428 F2 (function names) and F3 (length of the test file) wait for the weekly review.
- ADR-044 is still `proposed`; the landing accepts it.

## How to check it
`uv run --frozen pytest -q tests/test_alert.py`

## How to remove it
Revert this task's commits. The limit of three a day comes back, and the two currency signs pass again.
