---
id: HANDOFF-0129
type: handoff
created: 2026-12-13T21:50:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-14T22:14:42-08:00
report: docs/audit/AUDIT-0381-review-handoff-0129:build-cycle-3.md
depends_on: [HANDOFF-0119]
---

# Proposal 0129: the auditor is shown what the labels were drawn from

Drafted by the conductor from the first live eval of the scorer (AUDIT-0303 F8). It stands alone, and is best built before HANDOFF-0123, whose item 6 then splits the module it changes.

## Why
Measured on 2026-12-13 at 21:38 from the main checkout, on the ten labels Michou confirmed that day: intent 5 of 10, pass 2 of 8, screen 1 of 2, context 3 of 10, no-merge 1 of 2, red-first 8 of 8, outputs 8 of 8; no gate labelled fail scored pass.
- **No judged verdict contradicts a label.** All 12 misses on intent, pass and screen are a label of pass or fail scored `unscored`. The auditor's reasons name three gaps.
- **The goal is cut off.** The brief's task is the intent's summary, clipped (`kgme/agent_score.py:121`). Four of the five intent misses say so.
- **No review verdict is in the trace.** A review runs under its own run id, so a builder's PASS is not among its events. Five of the six pass misses say so.
- **No commit is visible.** Bash text is not in the ledger. All six say so.
- **Context was labelled blind.** The labels say `unscored`, drafted in a workspace with no trace stream. The main checkout has it: 5 pass, 2 fail, 3 unscored. One of the two fails called Bash 28 times, Grep once and Read never, so its reading may sit in Bash; the other was not looked at. One pass cites "0 reads before the first write" (lines 176 and 221 to 224, read and not run).
- **Each auditor session commits the ledger:** 26 sessions, 26 ledger commits on `main` (reflog).
- **The auditor's verdicts move between runs.** A second eval about 20 minutes later gave intent 2 of 10 and pass 1 of 8 on the same ten labels: three intent verdicts and one pass verdict went from pass to unscored. The outputs of both runs are kept in the conductor's profile, folder keep/eval-1213.

## What
1. **The brief carries the whole task,** from the intent's payload when it is still on disk, and says the task is clipped when it is not.
2. **A builder run's trace gains the review and gate events of its unit** that fall between its intent and its outcome. How a review links to the session that ran it is not verified; the builder reads that first and falls back to the handoff id in the task plus the window. The auditor may cite those ids.
3. **A commit made during the run is a fact,** read from wherever the record holds it, and `unscored` where it holds none.
4. **`context` is `unscored`, never fail, when a Bash call came before the first write and no file-tool read did.** The reason says the reading may be in Bash.
5. **A `context` pass cites at least one read.**
6. **An eval syncs the ledger once, at its end.** Not verified how the session-end hook can be told; if it needs a hook change, that part is listed for Michou and not built.

## Tests, red first
- A run whose payload holds a 600-character task: the brief has all of it.
- A builder run with a PASS outcome of its unit inside its window: the brief lists it, and a stub verdict citing its id is kept.
- A run with Bash, then Edit, and no read: `context` is unscored with the reason.
- A run whose only read has no parsed path: the pass cites that read's id.

## Outputs
- `kgme/agent_score.py`, `kgme/agent_score_io.py`
- `tests/test_agent_score.py`, `tests/fixtures/agent_score/`
- `skills/kgme-auditor/SKILL.md`
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. The conductor runs the live eval twice from the main checkout; the report gives each dimension beside the figures above and the count of verdicts that changed between the two runs, and no auditor reason says the task is cut off.

## Michou's part
The `context` labels of the eval set. **Answered, 2026-12-14: live.** The nine passes of the main checkout's code check are the labels, not hand-checked; the two fails stay `unscored`. The report lists any label item 4 or 5 then contradicts.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| Item 4 changes what the context gate certifies: a blind run is unscored and no longer fails | 3 | 0.5 | 1.5 | yes; Michou took the recommendation |
| Review events join the trace by window when no link exists | 2 | 0.3 | 0.6 | no, listed |
| No agreement threshold is set; the figures are reported | 2 | 0.3 | 0.6 | no, listed |

## Needs from Michou
**Answered, 2026-12-14 (board card t_72e60459): adopt, item 4 kept.**
