---
id: AUDIT-0500
type: report
status: final
handoff: HANDOFF-0172:pair
author: codex
source: inferred
sources: ["HANDOFF-0172:pair", "staged diff sha256 35fd87397b8b81928e649a07d1399a5a18153816500c26ee5380c0e6917bf2e7"]
tier: 2
created: 2026-12-30T19:57:48-07:00
period: 2026-12-30
review_cycle: 1
reviewer: claude-fable-5-2
verdict: PASS
open_blocking: []
---

# Review of HANDOFF-0172:pair, cycle 1

Reviewer `claude-fable-5-2` via `codex exec --json -s read-only`, diff sha256 `35fd87397b8b81928e649a07d1399a5a18153816500c26ee5380c0e6917bf2e7`. Verdict **PASS**: blocking 0, transient 0, cosmetic 0, advisory 4 (resolved rows excluded). Written by `kgme review`; the reviewer's text is verbatim below.

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/loop.py:223 | `close_status` reads only the newest ok outcome, so a pair that ends BLOCK then PASS reads "ready" where a lone BLOCK read "ended". Under `kgme crew` a "ready" task skips quarantine (kgme/crew_io.py:1108) and goes to the mechanical merge gate, which does not read review state, so it can reach the integration branch with a finding open. `loop_state` and `kgme land` still hold the block, and the file is outside this task's Outputs. The report discloses the "ready" label but not the crew consequence. | A follow-up handoff: `close_status` refuses "ready" while `review.loop_state(after).open_ids` is non-empty. Add a `docs/DEBT.md` row until then. |
| F2 | advisory | kgme/review_run.py:162 | `run_cycle(*given, **named)` drops the explicit, typed signature its three callers in `kgme/crew_io.py` rely on. The function that now holds every effect of a cycle is `cycle_steps` (line 166), which the `read_*`/`write_*`/`run_*` grep of ADR-015 no longer lists. | Give `run_cycle` its parameters back and pass them through; name the generator `run_cycle_steps`. |
| F3 | advisory | kgme/review_run.py:221 | `recorded_whole(head, model)` runs only when a gate is named. A single `--skip-check` review whose `--reviewer` value contains a space can therefore write ` gate=<id>` into its own intent, and `green_before` would read it as the named gate. In practice the harness rejects such a model name, so no PASS follows. The pair path is always checked. | Run the `recorded_whole` check on every route, not only when `leaned` is set. |
| F4 | advisory | kgme/review_run.py:334 | Renumbering runs only for a pair side. A `--second` that completes a pair after one reviewer died keeps its own ids, so its new `F1` can collide with a non-blocking `F1` in the surviving audit, and one ruling would then cover both. This is today's `--second` behaviour, not a regression. | Apply `review_pair.read_renumbered` when `second` is set as well. |

## Verdict

PASS

## Reviewer text

## Findings

| id | class | file:line | finding | fix |
|---|---|---|---|---|
| F1 | advisory | kgme/loop.py:223 | `close_status` reads only the newest ok outcome, so a pair that ends BLOCK then PASS reads "ready" where a lone BLOCK read "ended". Under `kgme crew` a "ready" task skips quarantine (kgme/crew_io.py:1108) and goes to the mechanical merge gate, which does not read review state, so it can reach the integration branch with a finding open. `loop_state` and `kgme land` still hold the block, and the file is outside this task's Outputs. The report discloses the "ready" label but not the crew consequence. | A follow-up handoff: `close_status` refuses "ready" while `review.loop_state(after).open_ids` is non-empty. Add a `docs/DEBT.md` row until then. |
| F2 | advisory | kgme/review_run.py:162 | `run_cycle(*given, **named)` drops the explicit, typed signature its three callers in `kgme/crew_io.py` rely on. The function that now holds every effect of a cycle is `cycle_steps` (line 166), which the `read_*`/`write_*`/`run_*` grep of ADR-015 no longer lists. | Give `run_cycle` its parameters back and pass them through; name the generator `run_cycle_steps`. |
| F3 | advisory | kgme/review_run.py:221 | `recorded_whole(head, model)` runs only when a gate is named. A single `--skip-check` review whose `--reviewer` value contains a space can therefore write ` gate=<id>` into its own intent, and `green_before` would read it as the named gate. In practice the harness rejects such a model name, so no PASS follows. The pair path is always checked. | Run the `recorded_whole` check on every route, not only when `leaned` is set. |
| F4 | advisory | kgme/review_run.py:334 | Renumbering runs only for a pair side. A `--second` that completes a pair after one reviewer died keeps its own ids, so its new `F1` can collide with a non-blocking `F1` in the surviving audit, and one ruling would then cover both. This is today's `--second` behaviour, not a regression. | Apply `review_pair.read_renumbered` when `second` is set as well. |

## Verdict

PASS

## Notes

Reviewed sha256 prefix `35fd87397b8b8192`, matching the `.sha` file. I ran nothing: the sandbox is read-only, so the red-then-green claim for `tests/test_review_pair.py` and `make check` rest on the review's gate, not on me.

Acceptance item 2 is pending with the conductor after landing, as the disposition states and the report lists.

**Coverage against the handoff's test list.** Each line has a test in `tests/test_review_pair.py`:
- **One check, two intents, both PASSes land:** `test_one_check_two_intents_that_name_it_and_both_passes_land`.
- **One changed byte:** `test_one_changed_byte_after_the_gate_runs_the_check`, plus the unreadable-tree and later-gate cases.
- **Gate red, narrow, other unit, or older than a later red:** `test_a_pass_counts_only_on_the_latest_gate_and_only_when_it_names_it` and the `NOT_ONE` parametrised cases.
- **PASS and BLOCK in both orders:** `test_a_block_from_either_stands_in_both_orders_of_ending`, four combinations, landing refused with exit 2.
- **Both block with F1:** `test_two_blocks_on_f1_are_two_findings`, including two rulings and the next cycle's table.
- **One reviewer dies:** `test_one_reviewer_dies_and_second_finishes_with_no_check`.
- **Overlap in time:** `test_the_reviewers_overlap_in_time`, with a two-party barrier.
- **Old records:** two tests of their own.

**What I traced by hand and found sound.**
- **`green_before`:** a named gate must be the unit's last gate before the intent, full and green with a tree. An intent that names none falls to the old rule unchanged. An empty or cut name counts for nothing.
- **Naming a gate:** a single review names a gate only when it is newer than every intent, which is the old rule's condition. `--second` names one only after the tree snapshot matches. A pair names the gate it just ran, and refuses if another session's gate got in between.
- **`loop_state`:** two outcomes of one pair merge into one cycle, with open findings added in either order and one sha for the repeat rule. A `--second` completion stays its own cycle, as today.
- **Recording:** ledger appends from the two reviewer threads are safe (`flock` in `ledger._write_line`). Audit ids and finding ids are handed out by the main thread only.
- **`last_audit`:** it can now be two ids joined by a comma. All four readers go through `read_audit_table` or print it, so none breaks. Two empty tables join to one `(none)` row.

**ADR-015.** `kgme/review_pair.py` is 252 lines with no comment, docstring, TODO or `shell=True`, and adds no dependency. `kgme/review_run.py` was already over 300 lines and grows by about 26 to 716. The test file is 509 lines.
