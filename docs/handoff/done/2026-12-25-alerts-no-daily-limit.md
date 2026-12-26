---
id: HANDOFF-0156
type: handoff
created: 2026-12-25T17:02:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-25T17:40:37-08:00
report: docs/audit/2026-12-25-alerts-no-daily-limit.md
depends_on: [HANDOFF-0153]
---

# Proposal 0156: alerts have no daily limit (applies ADR-044)

## Why
Michou lifted the limit of three alerts a day on 2026-12-25 (vault note 01MAQXT9ES80TR7FH7R8KQQF7P). `kgme alert` still refuses the fourth.

## What
1. **The daily count goes:** the constant, the count, its refusal, the Pacific day helper if nothing else uses it, and every "left today" in the output, the dry run included.
2. **What stays, unchanged:** the fixed recipient, one delivered alert per problem, the refusal of a problem whose send has no recorded result, the lock, the text rules and the Telegram fallback.
3. **The currency check reads the text as typed as well as its normalised form** (AUDIT-0428 F1, accepted by the conductor: two rare signs pass today). F2 and F3 of that audit are left for the weekly review.

## Tests, red first
- Ten different problems in one day: ten sends.
- A delivered problem is refused the same day and a month later.
- A failed problem may be tried again more than three times in a day.
- Two processes at once with one problem: one send.
- A text with U+20A8 or U+FDFC is refused.
- The output and the dry run name no daily count.

## Outputs
- `kgme/alert.py`, `kgme/alert_io.py`
- `tests/test_alert.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. After landing, `kgme alert --dry-run` with a new problem prints the message and no daily count. The conductor does this.

## Needs from Michou
Nothing.
