---
id: HANDOFF-0137
type: handoff
created: 2026-12-14T22:37:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-14T23:23:51-08:00
report: docs/audit/AUDIT-0386-review-handoff-0137:build-cycle-1.md
depends_on: []
---

# Proposal 0137: the atlas slice tests stop depending on how many documents name a file

Stands alone and goes first: until it lands, `make check` is red on `main` and no `kgme land` can pass. Drafted by the conductor.

## Why
- **`make check` is red on `main` since 12-14 at 22:14:53** (commit 48e44b2: ADR-037 and proposal 0135). Two tests of the slice suite fail: the one that a handoff slice names its files, tests and importers, and C4 F10. Read from the process log of the landing of HANDOFF-0129 (ledger outcome 22:29:59, not landed, merge aborted): 2 failed, 1,589 passed.
- **The cause is the budget, not the code.** Both tests take the slice of HANDOFF-0047 on a clone of the committed tree and expect the session module's seed block in it. A slice is cut at 3,000 tokens, seeds in path order, and each seed lists every document that names it. The two new documents name the config file and the CLI module, which sort before the session module: 176 characters more, and the session block is the first one cut. Measured with `kgme atlas --slice HANDOFF-0047`: the block is there in a workspace cut at c8a58e4 and gone on `main` at 71f5f7c, where 17 of 25 seeds are cut.
- **The margin was under 64 characters.** Taking the config file's name out of both documents was tried in the working tree and put back: the block stayed out.
- **Any new document that names one of those files breaks the check again.** No diff under review can reach these tests; the three gates of HANDOFF-0129 were green on c8a58e4.

## What
1. **No test of the slice suite asserts that a named seed or list entry survives the default budget on the repository's own tree.** Such a test builds its own small tree in a temporary folder, or asks for a budget it sets itself, large enough for the whole slice.
2. **One test keeps the default budget on the clone** and asserts only what holds at any size: the text fits the budget, and the last line names what was cut.
3. **The builder searches the suite for every assertion of the kind in 1,** the two failing tests first.

## Tests, red first
- The two failing tests are the red: quoted red on the base, green after.
- A new case: a tree where forty documents name the seeds that sort first; the assertions of item 1 still hold.

## Outputs
- `tests/test_atlas_slice.py`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes on the branch and in the landing.
2. The report quotes the two tests red, then green, and the new case.

## Reversibility
Revert the merge.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| The tests change and the slice does not: a slice that cuts 17 of 25 seeds stays as it is | 2 | 0.4 | 0.8 | no, listed |
| Not done instead: rewording other documents to fit under the budget | 2 | 0.2 | 0.4 | no, listed |

## Needs from Michou
His word to open it. Until it lands, HANDOFF-0129 keeps its PASS (AUDIT-0381) and waits, and so does every other landing.
