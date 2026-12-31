---
id: AUDIT-0502
type: report
status: final
handoff: HANDOFF-0177
author: claude-code
source: inferred
sources: ["HANDOFF-0177", "AUDIT-0500", "AUDIT-0501", "kgme/loop.py", "kgme/review_run.py", "tests/test_loop_pair.py"]
tier: 2
created: 2026-12-30T20:50:00-07:00
period: 2026-12-30
---

# HANDOFF-0177: a pair that disagrees is not ready

A run whose two reviewers disagree, or that lost one of them, now ends as "ended", and its reason names the reviewer. Acceptance item 2 is pending: it is the conductor's, after landing.

## What changed
- **`close_status`** asks what it asked before, then `pass_hold`: does a BLOCK stand on the diff of the last PASS (`land.standing_blocks`, used as it is), and if a pair was announced on that diff, do PASSes of two different models stand on it (`pair_gap`).
- **`ended_reason`** is the second pure function. It gives the blocker or the missing reviewer. It keeps the general sentence when a red gate or another diff came after that PASS, since the pair is then no longer why the run ended.
- **`cycle_steps`** checks `recorded_whole` on every route. The later check of the Nous route repeated it and is gone.
- **`--second`** goes through `read_renumbered`.

## Decisions
- **`close_status` also takes the events before the run,** as an optional fourth argument, and both callers pass them. Landing judges all events of a diff. Without them, a BLOCK of an earlier run that a ruling had let through would read "ready" here and be refused by `kgme land`.
- **What a `--second` may keep.** A pair keeps every id that was in the table it was shown. A `--second` is shown the first audit, so that rule alone would let a new F1 pass for the F1 already there. `read_kept_rows` keeps an id only if the unit never used it, or if the first audit has that id at the same `file:line`. Every other finding gets the next free id, and the audit lists what moved.
- **An unused id stays as the reviewer wrote it,** where a pair would renumber it. `test_a_second_review_is_its_own_cycle_and_never_halts_on_the_same_diff` (`tests/test_land_two.py:362`) expects an unused F7 to stay F7. The handoff's aim does not need that to change, so the test is untouched.

## Tests
`tests/test_loop_pair.py` has one test for each line of the handoff's list, and more for earlier runs, the reason after a later diff, a repeated finding and an old ruling. Seen red before the fix, each on its own assertion:
- the disagreeing pair, both orders
- the pair that lost a reviewer, both orders
- the BLOCK of an earlier run
- the crew task, which was integrated
- the reviewer name holding ` gate=x`, which was reviewed
- the new F1 of a `--second`, against the first audit and against an old ruling

The cases that must stay as today were green before and after: two PASSes, a fix on a new diff, single reviews, the reason after a later diff, a repeated finding. In `tests/test_loop.py` only the helper changed.

In the builder's sandbox the same 28 tests of `test_loop.py`, `test_review_run.py` and `test_crew_run.py` fail before and after the change with "Operation not permitted": 26 write the main checkout's test ledger and two run `ps`. `ruff` was refused there. The gate of the review runs all of them.

## Known limits
- **Same id, same line, another finding.** A `--second` that gives a new finding the id and the exact `file:line` of one in the first audit keeps that id.
- **A repeated finding whose line is written differently** gets a new id. It then counts as new, and an old ruling does not cover it.
- **A PASS whose summary has no readable diff hash** is judged as before, since there is no diff to look up. `kgme review` always writes one.
- **F2 and F5 of the two audits stay open,** as the handoff says.

## How to check it
`uv run --frozen pytest -q tests/test_loop_pair.py`
