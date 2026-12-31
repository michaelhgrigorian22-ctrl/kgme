---
id: HANDOFF-0172
type: handoff
created: 2026-12-28T19:40:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-30T19:57:48-07:00
report: docs/audit/2026-12-28-one-check-two-reviewers.md
depends_on: []
---

# Proposal 0172: one full check, then both reviewers at once

First item of HANDOFF-0171. It shares no file with HANDOFF-0173 or HANDOFF-0174.

## Why
Safety code needs two PASSes on one diff. Today each review runs its own full check, on the same tree: the second took 506 s on HANDOFF-0169 and 521 s on HANDOFF-0170, and the ledger shows the same `tree=` both times. Three places cause it: `second_refusal` in `kgme/review.py` wants a PASS first, `kgme/commands/review.py` always runs the check, and `green_before` in `kgme/land.py` wants a green check just before each review.

## What
1. **`kgme review --also <model>`** runs one check, then `--reviewer` and `--also` side by side on that diff. Both are held to today's rules before the check starts: neither is the builder, an open-weight model or the other one.
2. **`--second` reuses a green check.** When the working tree's snapshot equals the tree of the unit's last full green gate, no check runs, and a line says which gate it leans on. Any difference, an unknown tree or a narrower scope runs it as today.
3. **Each review's intent names its gate.** `green_before` accepts an intent when the gate it names is in the same unit, came before it, was full and green with a tree, and is the unit's latest gate at that moment. An intent that names none follows today's rule, so old records keep their answer.
4. **The pair is recorded as two reviews that cannot hide each other:**
   - each has its own scratch files, intent, audit and outcome;
   - finding ids never collide: code gives the second reviewer's new findings the next free ids, in its audit too;
   - a BLOCK from either leaves the unit blocked with that finding open, whichever ended first;
   - the next cycle is shown the open findings of both audits;
   - the pair is one cycle for the halt rules, and the same diff read by two models is no repeat.
5. **The command** prints both verdicts and both tables, and exits 0 only on two PASSes. If one reviewer gives no usable answer, the other's result stands on record, and `--second` completes the pair without a new check.
6. **`kgme/review_pair.py`** holds the new code and joins `PROTECTED_FILES`.

## Tests, red first
- A pair on a green tree: the check runs once, two intents name it, and `kgme land` counts both PASSes.
- One changed byte after the gate: `--second` runs the check.
- A gate that is red, narrow, from another unit, or older than a later red one: the PASS does not count.
- PASS and BLOCK, in both orders of ending: blocked, the finding open, landing refused.
- Both block with `F1`: two ids, two rulings possible, both in the next cycle's table.
- One reviewer dies: the other is recorded, and `--second` finishes with no check.
- The reviewers overlap in time, shown with stand-ins that wait for each other.

## Outputs
- `kgme/review_pair.py`, `kgme/review.py`, `kgme/review_run.py`, `kgme/review_io.py`, `kgme/commands/review.py`, `kgme/land.py`
- `tests/test_review_pair.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. After landing, by the conductor: the next safety change shows one full check and two PASSes in the ledger.

## Needs from Michou
Nothing. It is safety code, so it lands on two PASSes and leaves a sheet with its undo.
