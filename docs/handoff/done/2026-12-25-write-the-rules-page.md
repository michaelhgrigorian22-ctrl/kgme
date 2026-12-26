---
id: HANDOFF-0161
type: handoff
created: 2026-12-25T19:16:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-25T20:16:49-08:00
report: docs/audit/2026-12-25-write-the-rules-page.md
depends_on: [HANDOFF-0160]
---

# Proposal 0161: write the rules page

## Why
This is part 2 of HANDOFF-0160. `kgme land` closes a handoff when a branch with its report lands, and the guard opens a path only while the handoff that names it is open. So the page needs a handoff of its own, opened once part 1 is on `main`.

## What
Copy the page in `docs/audit/2026-12-25-current-rules.md` to `docs/rules.md`, character for character, except:
1. The two lines HANDOFF-0160 gives, for `his.alerts` and `data.nous`, replace the old ones.
2. `modified:` is the time of writing.

Change no other rule. A rule that looks wrong is named in the report, not fixed.

## Outputs
- `docs/rules.md`
- one report under `docs/audit/`

## Acceptance test
1. `kgme rule list` prints 51 rules.
2. `make check` passes.
3. The next builder launch carries the page. (judge: conductor, from the ledger)

## Needs from Michou
Nothing. His words for the two changed lines are quoted in HANDOFF-0160.
