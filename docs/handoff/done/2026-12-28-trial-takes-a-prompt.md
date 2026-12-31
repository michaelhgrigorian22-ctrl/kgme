---
id: HANDOFF-0173
type: handoff
created: 2026-12-28T19:41:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-30T19:34:39-07:00
report: docs/audit/2026-12-28-trial-takes-a-prompt.md
depends_on: []
---

# Proposal 0173: test a review prompt before it goes live

First half of item 2 of HANDOFF-0171. HANDOFF-0174 needs it.

## Why
`kgme review trial` replays recorded faults through a reviewer, but always with the prompt on `main`. So a new prompt could only be measured after it had started judging real work.

## What
1. **The cases file may name a prompt:** one optional top-level key, `prompt`, a path to a text file, relative to the cases file or absolute. Without it, nothing changes.
2. **It is checked before anything is sent:** it exists, is a regular file and not a link, is UTF-8, is not empty, and holds `$PRIOR_FINDINGS` and `$DISPOSITIONS`. A failure names the reason and exits 2. An unknown top-level key is refused too.
3. **The output says which prompt ran:** its path and the first 16 characters of its sha256, in the first line and beside the totals, for the live prompt too.
4. **The totals add three counts:** findings raised, how many were called blocking, and characters in the replies.
5. **Only the trial takes it.** `kgme review` has no such switch, and no config key is added.

## Tests, red first
- With a prompt named, the text sent holds that prompt's words and not the live one's, on the Claude route and the Nous route.
- Without one, the text sent is the same as before, byte for byte.
- A missing file, a link, an empty file, a file without a placeholder and an unknown key: refused, and nothing is sent.
- The hash printed is the hash of the text used.

## Outputs
- `kgme/review_trial.py`, `kgme/commands/review_trial.py`
- `tests/test_review_trial.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.

## Needs from Michou
Nothing. `kgme/review_trial.py` is safety code, so it lands on two PASSes.
