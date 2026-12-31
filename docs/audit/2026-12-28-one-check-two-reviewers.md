---
id: AUDIT-0490
type: report
status: final
handoff: HANDOFF-0172
author: claude-code
source: inferred
sources: ["HANDOFF-0172", "ADR-034", "ADR-041", "kgme/review_pair.py", "kgme/review_run.py", "tests/test_review_pair.py"]
tier: 2
created: 2026-12-28T20:52:00-07:00
period: 2026-12-28
---

# HANDOFF-0172: one full check, then both reviewers at once

`kgme review --also <model>` is built, `--second` reuses a green check of the same tree, and each review's intent names its gate. Acceptance item 2 is pending: it is the conductor's, after landing.

## How it works
- **Steps.** `run_cycle` is now `cycle_steps`, the same code with three stops: checked, announced, answered. A single review runs through them. A pair takes both to "announced", so both intents are written before either reviewer starts, then runs the two reviewers at once.
- **Recording.** The first to end is recorded at once and the other when it ends, always by the main thread. Audit ids and finding ids are never handed out at the same moment.
- **The gate.** An intent carries `gate=<id of the gate note>`. `green_before` accepts it only when that is the unit's latest gate before the intent, full and green with a tree. A cut or empty name counts as no gate.
- **The pair.** Both intents carry `pair=yes`. `loop_state` joins two outcomes of one gate into one cycle, and their open findings add up, in either order.
- **Ids.** A finding whose id was in the table the reviewer was shown keeps it. Any other gets the next id above every id the unit has used. The audit lists what moved.
- **Next cycle.** `last_audit` names both audits, and the table shows both. A row one reviewer calls resolved is left out while the other has it open.

## Decisions
- **"The second reviewer" is the one that ends second.** Waiting to number them in a fixed order would lose the first result if the process died.
- **A pair always runs the full suite.** A documents-only check is narrow and cannot be named, so a pair on `docs/charter.md` would not have counted.
- **A review after a narrow check names no gate** and follows the old rule, so a documents diff still lands on one PASS.
- **A diff that already has a PASS is refused by `--also`**, which points to `--second`. Running the pair would halt on a repeated diff after paying for two reviews.
- **`--also` refuses `--second` and `--skip-check`.**
- **The builder is refused before the check on every route** for a pair. A single review still does that for Nous only, as before.

## Known limits
- **`close_status` in `kgme/loop.py` reads the newest outcome only.** Under `kgme loop`, a pair that ends BLOCK then PASS can be shown as "ready". It cannot land: the block stands in `loop_state` and in `kgme land`. The file is outside the Outputs.
- **If the process dies while the second reviewer runs,** the first result is on record and the other intent stays open. `--second` completes it.
- **`docs/readers/review-loop.md` does not describe `--also` yet.** It is outside the Outputs.

## Tests
`tests/test_review_pair.py` was red first, because `--also` did not exist, and covers each line of the handoff's list. Old records have two tests of their own. No existing test was changed.

In the builder's sandbox, tests in `test_review_run.py`, `test_loop.py` and `test_loop_codex.py` that write the main checkout's test ledger fail with "Operation not permitted". `ruff` was refused there too. The gate of the review runs both.

**Two gates were red, both only on the same nine tests, which this diff cannot reach:** four in `tests/test_daily.py` and five in `tests/test_capture_review.py`. They freeze 23:59:59 Pacific time, and the Mac was on Mountain time, where that moment is already the next day. With `TZ=America/Los_Angeles`, `tests/test_daily.py` passes. In the first gate the other 3,375 tests passed, with `ruff` and `kgme lint`. HANDOFF-0175 fixed the cause on `main`, and this branch now holds that fix.

## Acceptance
1. `make check`: run by the review's gate.
2. The next safety change shows one full check and two PASSes: **pending**, by the conductor after landing.

## How to check it
`uv run --frozen pytest -q tests/test_review_pair.py`
