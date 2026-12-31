---
id: HANDOFF-0177
type: handoff
created: 2026-12-30T19:35:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-30T20:47:05-07:00
report: docs/audit/2026-12-30-a-pair-that-disagrees.md
depends_on: [HANDOFF-0172]
---

# Proposal 0177: a pair that disagrees is not ready

Closes three findings of AUDIT-0500 and AUDIT-0501 on HANDOFF-0172. It is also the first safety change reviewed with `--also`, which settles acceptance item 2 of that handoff.

## Why
`close_status` in `kgme/loop.py` reads the newest verdict only. Two reviewers of one check can end BLOCK, then PASS, and the run reads "ready". Under `kgme crew` a ready task skips quarantine and can reach the integration branch with a finding open. `kgme land` refuses it. Two parts of KGME answer the same question differently.

## What
1. **`close_status` follows landing's rule.** A run is "ready" or "closed" only if, besides what it asks today, no BLOCK stands on the diff of its last PASS. `land.standing_blocks` already decides that, by reviewer and diff: use it, and write no second rule.
2. **A pair needs both.** When a pair was announced on that diff (`review.pair_of` of its intents), PASSes of two different reviewers stand on it. One reviewer that died leaves the run "ended", in either order of ending. A later `--second` PASS on the same diff completes it.
3. **The reason says why.** For a run ended by 1 or 2 it names the reviewer that blocked or gave no verdict, not the general sentence.
4. **`cycle_steps` in `kgme/review_run.py` checks `review.recorded_whole` on every route,** not only when a gate is named. A reviewer name with a space could otherwise write a gate into its own intent.
5. **`--second` numbers its findings like a pair:** `review_pair.read_renumbered` runs for it too, so a new finding cannot take the id of one in the other reviewer's audit.

Not here: the open signature of `run_cycle` (F2), and the size of `tests/test_review_pair.py` (F5).

## Tests, red first
- PASS and BLOCK of one pair, in both orders: "ended", and the reason names the blocker.
- PASS and PASS: "ready", and "closed" with a commit.
- PASS and no verdict, in both orders: "ended"; then a `--second` PASS: "ready".
- A BLOCK, a fix, then a PASS on the new diff: "ready", as today.
- A single review with no pair: every case as today.
- A crew task whose pair disagreed is quarantined.
- A reviewer name holding ` gate=x` is refused with no gate named, and nothing is written.
- A `--second` whose new finding is called F1 while the first audit holds another F1 gets the next free id.

`test_f3_a_run_closes_only_on_a_final_pass_with_a_commit` in `tests/test_loop.py` builds events without an id or a job. Its helper may add them. No assertion there changes.

## Outputs
- `kgme/loop.py`, `kgme/review_run.py`
- `tests/test_loop_pair.py`, `tests/test_loop.py` (the helper only)
- one report under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. The ledger shows one full check and two PASSes on this diff, by `--also`. Judged by the conductor.

## Needs from Michou
Nothing. `kgme/review_run.py` is safety code, so it lands on two PASSes.
