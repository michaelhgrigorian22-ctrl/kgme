---
id: HANDOFF-0150
type: handoff
created: 2026-12-25T14:09:00-08:00
from: michou
to: claude-code
tier: 2
status: done
completed: 2026-12-25T14:44:49-08:00
report: docs/audit/2026-12-25-reviews-through-nous.md
depends_on: [HANDOFF-0107]
---

# Proposal 0150: reviews through Nous (applies ADR-031 and ADR-036)

It replaces item 9 of HANDOFF-0108, whose integration branch was cut from an old `main`. Part A is new files only and starts now. Part B edits the review code and waits for HANDOFF-0145.

## Why
- **Michou opened Nous on 2026-12-25** (vault notes 01MAQK94ETK655CTMP8BSC8HYR and 01MAQKRN1XRJXVCN75M8ZPP4CA). `kgme.toml` now gives it class `code`: code and documents, never the vault or the ledger.
- **`run_diff` in `kgme/diff_lane.py` has no caller.** It checks the class and the patch, then needs a `send` function that nobody wrote.
- **Safety code needs two different reviewers** (ADR-040), and today both would be Claude models. Nous carries other labs' strongest models.

## Measured on 2026-12-25 by the conductor, with no KGME content
- `hermes chat --oneshot --safe-mode` with provider `nous` answered from a DeepSeek and a GLM model on the login already in place.
- With an empty toolset argument, both models listed no tools. Without it, the same call listed 11, the terminal among them.
- `--format stream-json` prints one JSON object a line, of type `system`, `text` or `result`, with two plain `session` lines between them. The `result` line holds `exit_code`, `text` and `tokens`.

## What
**Part A**
1. **`send(model, text)`** in `kgme/nous_send.py`. It writes the text to a query file in a new empty folder outside the repository, runs that one command there with a fixed argument list, no shell and a timeout, and removes the folder. The toolset argument is always the empty string, and no caller can change it.
2. **The reply is trusted only when the stream is clean:** the `system` line names the model asked for, one `result` line has exit code 0 and text, and no line is of another type. Anything else raises, and the reply is not used.
3. **`review(model, handoff, patch)`** in `kgme/nous_review.py` calls `run_diff` with `send` and turns the reply into the findings table the review loop already parses. A reply without a readable verdict and table is a failed attempt, never a PASS.

**Part B**
4. **`kgme review --reviewer nous:<model>`** takes that route. The gate, the cycle count, the audit and the ledger lines are the same as for any reviewer, and the audit says the reviewer saw the patch and not the tree.
5. **Whose PASS counts.** `[models] nous_reviewers` lists the models whose PASS counts. Any other Nous model may block, and its PASS only sends the diff on to the next reviewer. The builder's own model never reviews.
6. **For safety code** a listed Nous model from another lab may be the second reviewer.

## Tests, red first
- The argument list always holds the empty toolset and safe mode, whatever the caller passes.
- A stream with a tool line, a different model, two results, no result or a non-zero exit: refused.
- A patch that names `memory/` or `logs/`: nothing is sent, and the stub never runs.
- A reply that says PASS with no table, or PASS above a blocking row: not a PASS.
- A timeout leaves no folder behind.
- Part B: an unlisted model's PASS lands nothing, and its BLOCK blocks.

## Outputs
- `kgme/nous_send.py`, `kgme/nous_review.py`, `tests/test_nous_send.py`, `tests/test_nous_review.py`
- Part B: `kgme/review_run.py`, `kgme/review_io.py`, `kgme/land.py`, `tests/test_nous_route.py`
- one report for each part under `docs/audit/`

## Acceptance test
1. `make check` passes.
2. The conductor runs one live review of a landed diff through Nous, and the ledger shows the model, the class and the answer.
3. Five past diffs with known blocking findings go to each candidate model, and the report says how many each one caught.
