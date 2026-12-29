---
id: HANDOFF-0171
type: handoff
created: 2026-12-28T18:27:00-08:00
from: claude-code
to: claude-code
tier: 2
status: proposed
depends_on: []
---

# Proposal 0171: after the lab, what to bring into KGME

A brief for the conductor's next session. It builds nothing itself. On 2026-12-28 Michou asked for it and for the day's findings to be implemented (vault note 01MAZSTZ39HSSZ09XTZ3DS0X95). Take his additions first, write the handoffs below, then ask him once for all of them.

## What the lab showed
Final round: 13 practice tasks, 21 builds a side, same engine and models. Every build passed.

| | Lab's instructions | KGME's |
|---|---|---|
| All 21 builds | 74.0 min, $33.66 | 99.0 min, $45.48 |
| Builder, per hard build | 3.5 min | 3.6 min |
| One review of a hard build | 81 s | 135 s |

- **The gain is the reviewer's.** The builder was no faster on a quarter of the text.
- **Likely cause:** in 22 hard reviews KGME's prompt drew 95 table rows, and 91 blocked nothing. The lab's page asks only for what blocks.
- **Not tested:** KGME's full check (8 to 16 minutes each time in three recent safety changes), whether a shorter review misses more, and cheap models as builders.

KGME's totals leave out 26 s and $1.17 that the lab's verdict reader added to its side.

## What to do, in this order
1. **One check, two reviewers** (new handoff). A safety change runs the full check twice on one tree: the second took 506 s on HANDOFF-0169 and 521 s on HANDOFF-0170. Run it once, then start both reviewers together. Three places stop that: `second_refusal` in `kgme/review.py` wants a PASS first, `kgme/commands/review.py` always runs the check, and `green_before` in `kgme/land.py` wants a green check before each review. `kgme/crew_io.py` already skips a check on a green tree. Landing still needs both PASSes on one diff.
2. **A shorter review** (new handoff, `control/review/prompt.md`). Start from the lab's reviewer page. Keep table rows for blocking findings, since the parser and the rulings read their ids. Other remarks become a few lines of Notes: some led to real fixes (HANDOFF-0166, HANDOFF-0168). Add "name every blocking fault in the first review", which is untested. Accept it when `kgme review trial` on the six recorded faults still finds five, as Fable did on 12-25, in under the 774 s it took then.
3. **HANDOFF-0149 as adopted,** for order, not speed. Nothing holds it now. It leaves the reviewer out, which item 2 covers. ADR-042 is still proposed.
4. **Two small real jobs through the lab,** no safety code. Then he picks: move, take parts or drop it (HANDOFF-0151). His numbered folders come with a move.

Items 1 and 2 share no file, so build them side by side. Both touch protected files: Opus builds, two other models review.

## Other open handoffs
- **HANDOFF-0143:** he said go on 12-25 and it waited for the lab. Build it after item 1; both may edit `kgme/review_run.py`.
- **HANDOFF-0127:** HANDOFF-0165 and HANDOFF-0168 replaced both its parts. Archive it.
- **Waiting on him, not urgent:** the board hook (HANDOFF-0152) and Instinct's mail set-up (HANDOFF-0146). Each report has the steps.

## His additions
Given 2026-12-28 with his go to start (vault note 01MAZVYMMMKNAEFZARNWSSQ5N1):
- A couple of tests with cheap models writing the code, beside the earlier rounds.
- A long brainstorm, when he is home: what a non-engineer builds in from day one so every new project leans deterministic. The lab and Desk begin it.

## Where things are
- **The lab:** workspace handoff-0151-lab at cdaed43. It never lands. The reviewer's page is in its 2-role folder.
- **Results and scripts:** keep/lab-live in the kgme-conductor profile, log.md first. The six faults and older loose ends: keep/christmas-1225.

## Outputs
- Handoffs for items 1, 2 and 4, in `docs/handoff/proposed/`.

## Acceptance test
1. His additions are written down before anything is opened.
2. After item 1, one safety change shows one check and two PASSes in the ledger.
