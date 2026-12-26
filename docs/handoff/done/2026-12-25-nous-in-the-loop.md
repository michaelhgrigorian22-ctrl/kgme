---
id: HANDOFF-0155
type: handoff
created: 2026-12-25T15:45:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-25T18:01:21-08:00
report: docs/audit/2026-12-25-nous-in-the-loop.md
depends_on: [HANDOFF-0145, HANDOFF-0150]
---

# Proposal 0155: Nous reviewers in the review loop, and a trial that measures them (second half of HANDOFF-0150)

## Why
HANDOFF-0150 landed the sender and the reply reader on 2026-12-25, and no command reaches them. Safety code needs a second reviewer from another model (ADR-040), and only Claude models can give one today. Nothing yet says how well any Nous model reviews.

## What
1. **`kgme review --reviewer nous:<model>`** goes through `nous_review.review`. The gate, the cycle count, the audit and the ledger lines are those of any reviewer. The audit names the model and the route, and says that the reviewer saw the patch and the handoff, not the tree. A task suffix on the unit is taken off before the handoff is looked up.
2. **Later cycles** send the earlier findings and the dispositions, as the Claude route does.
3. **Whose PASS counts.** `[models] nous_reviewers` lists the models whose PASS counts; missing or empty, none does. Any other Nous model may block, and its PASS is written as a note that lands nothing.
4. **The second reviewer of safety code** may be a listed Nous model. `kgme land` still wants two different models, neither of them the builder, and at least one of the two must have seen the tree.
5. **`kgme review trial --reviewer <id> --cases <file>`** measures a reviewer. A case is a patch the record kept, its handoff, and the blocking findings the record holds for it. The trial sends each case once, writes no verdict, no cycle and no audit, and prints for each case the findings raised beside the recorded ones, with calls, tokens and time. At most 30 calls. Whether a finding matches is judged by the conductor, and the report says so.
6. **The three faults the first review found** (AUDIT-0415): a finding row without a leading pipe is counted (F3), the timeout test proves that the grandchild died (F2), and `nous_profile` and the time limit are read from `kgme.toml` with today's values as defaults (F6).

## Tests, red first
- An unlisted model's PASS: `kgme land` refuses the branch. Its BLOCK: the diff is blocked.
- A listed Nous PASS and a Claude PASS on safety code: it lands. Two Nous passes: it does not.
- The builder's own model, asked for through Nous under its other spelling, is refused.
- A failed send three times ends the cycle as exhausted and never as a PASS.
- A trial leaves the loop state of its handoff as it was.
- A patch that names `memory/` or `logs/` is refused before anything is sent, in both commands.

## Outputs
- `kgme/commands/review.py`, `kgme/commands/review_trial.py`, `kgme/review_run.py`, `kgme/review_io.py`, `kgme/review.py`, `kgme/land.py`
- `kgme/nous_send.py`, `kgme/nous_review.py`, `kgme/review_trial.py`
- `tests/test_nous_route.py`, `tests/test_review_trial.py`, `tests/test_nous_send.py`, `tests/test_nous_review.py`, `tests/test_land_two.py`
- one report under `docs/audit/`, with the `kgme.toml` lines

## Acceptance test
1. `make check` passes.
2. The conductor runs the trial on five recorded diffs with at least four Nous models and the present reviewer, and records what each one caught.
3. One live review through Nous is in the ledger with its model, class and answer.
