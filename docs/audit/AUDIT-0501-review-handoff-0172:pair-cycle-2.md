---
id: AUDIT-0501
type: report
status: final
handoff: HANDOFF-0172:pair
author: codex
source: inferred
sources: ["HANDOFF-0172:pair", "staged diff sha256 35fd87397b8b81928e649a07d1399a5a18153816500c26ee5380c0e6917bf2e7"]
tier: 2
created: 2026-12-30T20:11:10-07:00
period: 2026-12-30
review_cycle: 2
reviewer: claude-sonnet-5-6
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0172:pair, cycle 2

Reviewer `claude-sonnet-5-6` via `codex exec --json -s read-only`, diff sha256 `35fd87397b8b81928e649a07d1399a5a18153816500c26ee5380c0e6917bf2e7`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 5 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/loop.py:223 | Still open. `close_status` reads only the newest ok outcome, so a pair that ends BLOCK then PASS can read "ready" where a lone BLOCK reads "ended". Under `kgme crew` a "ready" task skips quarantine and can reach the integration branch with a finding open (the `kgme/crew_io.py` path as traced in cycle 1; not re-traced here). `loop_state` and `kgme land` still hold the block. The report discloses the "ready" label but not the crew consequence, and `docs/DEBT.md` has no row for it. The file is outside this task's Outputs. | A follow-up handoff: `close_status` refuses "ready" while `review.loop_state(after).open_ids` is non-empty. Add a `docs/DEBT.md` row until then. |
| F2 | advisory | kgme/review_run.py:162 | Still open. `run_cycle(*given, **named)` drops the explicit, typed signature its callers in `kgme/crew_io.py` rely on. The effects of a cycle now live in `cycle_steps` (line 166), which a `read_*`/`write_*`/`run_*` grep no longer lists. | Give `run_cycle` its parameters back and pass them through; name the generator `run_cycle_steps`. |
| F3 | advisory | kgme/review_run.py:221 | Still open. `recorded_whole(head, model)` runs only when a gate is named. A single `--skip-check` review whose `--reviewer` value contains a space could write ` gate=<id>` into its own intent, and `green_before` would read it as the named gate. The harness should reject such a model name, so no PASS follows. | Run the `recorded_whole` check on every route. |
| F4 | advisory | kgme/review_run.py:334 | Still open. Renumbering runs only for a pair side. A `--second` that completes a pair after one reviewer died keeps its own ids, so a new `F1` can collide with a non-blocking `F1` in the surviving audit, and one ruling would cover both. This matches `--second` before this diff. | Apply `review_pair.read_renumbered` when `second` is set as well. |
| F5 | advisory | tests/test_review_pair.py:1 | The new test file is 509 lines, over ADR-015's "about 300". | Split it, for example into gate-reuse and `green_before` tests in one file and pair-run tests in another. |

## Verdict

PASS

## Reviewer text

I've checked the staged diff against the handoff, ADR-015, ADR-016 and the four earlier findings; no blocking finding so far. Writing up the verdict now.

## Findings
| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/loop.py:223 | Still open. `close_status` reads only the newest ok outcome, so a pair that ends BLOCK then PASS can read "ready" where a lone BLOCK reads "ended". Under `kgme crew` a "ready" task skips quarantine and can reach the integration branch with a finding open (the `kgme/crew_io.py` path as traced in cycle 1; not re-traced here). `loop_state` and `kgme land` still hold the block. The report discloses the "ready" label but not the crew consequence, and `docs/DEBT.md` has no row for it. The file is outside this task's Outputs. | A follow-up handoff: `close_status` refuses "ready" while `review.loop_state(after).open_ids` is non-empty. Add a `docs/DEBT.md` row until then. |
| F2 | advisory | kgme/review_run.py:162 | Still open. `run_cycle(*given, **named)` drops the explicit, typed signature its callers in `kgme/crew_io.py` rely on. The effects of a cycle now live in `cycle_steps` (line 166), which a `read_*`/`write_*`/`run_*` grep no longer lists. | Give `run_cycle` its parameters back and pass them through; name the generator `run_cycle_steps`. |
| F3 | advisory | kgme/review_run.py:221 | Still open. `recorded_whole(head, model)` runs only when a gate is named. A single `--skip-check` review whose `--reviewer` value contains a space could write ` gate=<id>` into its own intent, and `green_before` would read it as the named gate. The harness should reject such a model name, so no PASS follows. | Run the `recorded_whole` check on every route. |
| F4 | advisory | kgme/review_run.py:334 | Still open. Renumbering runs only for a pair side. A `--second` that completes a pair after one reviewer died keeps its own ids, so a new `F1` can collide with a non-blocking `F1` in the surviving audit, and one ruling would cover both. This matches `--second` before this diff. | Apply `review_pair.read_renumbered` when `second` is set as well. |
| F5 | advisory | tests/test_review_pair.py:1 | The new test file is 509 lines, over ADR-015's "about 300". | Split it, for example into gate-reuse and `green_before` tests in one file and pair-run tests in another. |

## Verdict
PASS

## Notes
- **Reviewed diff:** sha256 prefix `35fd87397b8b8192`, matching the `.sha` file. I did not recompute the hash, and I ran no tests or `make check`.
- **Prior findings:** the builder's dispositions give no answer to F1 to F4; they only mark acceptance item 2 as pending. None of the four is resolved in this diff.
- **Acceptance coverage:** each line of the handoff's "Tests, red first" list has a matching test in `tests/test_review_pair.py`. Item 1 (`make check`) belongs to the gate. Item 2 is the conductor's, after landing, and the report says it is pending.
- **Concurrency:** both intents are written before either reviewer starts. Outcomes, audit ids and renumbering are handled one after the other on the main thread. Scratch files are separate per side, and audit reservation still uses the shared scratch.
- **Cosmetic effect, not raised as a finding:** when both audits of a pair carry the same prior id, `join_tables` shows the next reviewers two rows with that id.
- **Narrow window:** the first PASS of a pair is on record while the second reviewer is still running, so a `kgme land` in that window would see only the PASS. Safety code needs two PASSes, and sequential `--second` already had the same window for other code.
