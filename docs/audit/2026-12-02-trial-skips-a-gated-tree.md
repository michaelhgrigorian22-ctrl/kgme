---
id: AUDIT-0270
type: report
status: final
handoff: HANDOFF-0114
author: claude-code
source: inferred
sources: ["HANDOFF-0114", "HANDOFF-0117", "ADR-008", "ADR-016", "ADR-034", "kgme/review.py", "kgme/review_io.py", "kgme/review_run.py", "kgme/crew_io.py", "tests/test_crew_trial_tree.py"]
tier: 2
created: 2026-12-02T22:00:00-08:00
period: 2026-12-02
---

# HANDOFF-0114: the merge trial does not check a tree its gate just passed

Built on branch `crew/HANDOFF-0117/build`, on top of HANDOFF-0117's four commits (AUDIT-0251), which are left as they were.

## The check value (HANDOFF-0113 superseded)
HANDOFF-0113 was never built, so no gate note carries `check=` today and there is one check, the full one. The rule built here, from the dispatch and the Note for HANDOFF-0114 in `docs/handoff/2026-12-02-design-leaves-the-gate.md`: **a gate note without `check=` counts as the full check; a note that carries any `check=` value never allows the skip.** The fourth test writes such a note in a fixture (`check=task`).

## What was built
1. **A gate records the tree it ran on** (item 1).
   - `kgme/review_io.py` `run_tree_snapshot(root)`: copies the real index (`git rev-parse --git-path index`) to a temporary file, runs `git add -A` and `git write-tree` with `GIT_INDEX_FILE` pointing at the copy, and returns the tree of the tracked and untracked, non-ignored files. The real index is only read. It writes a temporary index file and git objects, so its name says `run_` (review cycle 2 F4). Any failure returns `""`, and then no tree is recorded.
   - `kgme/review.py` `gate_summary(..., tree="")`: the `gate:` note reads `review:<unit> gate green failing=0 tree=<hash>`.
   - `kgme/review_io.py` `run_make_check(root)`, the gate both routes run (`kgme review` in `cli.py`, and the Codex supervisor), reads the tree **before** `make check` and again after. It keeps the tree only when the two are equal, and otherwise keeps `""`. `take_gate_tree(root)` hands the kept tree over once.
   - `kgme/review_run.py` `write_gate(..., tree=None)`: when no tree is passed it takes the tree `run_make_check` kept for the tree under review (`places.tree`, the workspace for a crew task). If there is none (no gate ran in this process, or the check changed a file), the note has no `tree=` and the trial runs whole.
   - `kgme/crew_io.py`: the Codex supervisor's cycle passes `take_gate_tree(ws)`. The integration gate records the integration head's tree (`<head>^{tree}`), the tree its trial ran on.
2. **The merge gate compares before it runs** (item 2). `run_merge_gate` takes `places` (the crew passes its own through `functools.partial`), reads the task unit's events and asks `review.green_gate`: the **last** `gate:` note on the unit, green, carrying `tree=`, carrying no `check=`. Then `run_task_trial` compares the merge commit's tree in the clone with it (`review.same_tree`). On a match it skips `make check`, still runs the acceptance commands, and the line reads `trial <sha>: tree <hash> green at gate N, make check not repeated`. That line gets its own ledger note, `task:<name>:trial`, written right after `task:<name>:integrated`. The note's summary starts with the line (about 95 characters with `vendor linked; `), and the variable part, `crew <handoff> task <name>`, comes after it. The crew's summaries are clipped at 200 characters, less the conductor's tag, so if anything is cut it is the task name, never the explanation (review cycles 1 and 2, F2).
3. **Any difference runs the whole trial, as today** (item 3). A moved base, a file changed after the gate, a later red gate, a gate with `check=` or a gate with no tree: `green_gate` returns nothing or the trees differ, so `make check` runs. A caller that passes no `places` (the test stubs in `tests/test_crew_run.py`) gets the full trial, as before.
4. **A red trial keeps its output** (item 4). `write_trial_output` writes the last 4,000 characters of `make check`'s stdout and stderr to `logs/scratch/crew/<run>/trial-<task>.txt`. The trial line names the failing count (`review.gate_failures`), up to ten failing tests (`review.failed_tests`, pytest's `FAILED`/`ERROR` lines) and the file. `run_merge_gate` now appends that line to the refusals beside `make check is red on the merge result`.
5. **What is no longer checked per task** (item 5): when a task's tree matched its green gate, nothing checks per task that the committed tree passes in a clean clone with a fresh environment. The integration gate (`run_task_trial(main, head, head, checks, "integration gate")`, which passes no gate tree) still runs `make check` once on the whole in a clean clone, and every task's acceptance check with it.

## Two deviations, and why
- **The note holds the first 32 hex characters of the tree, not all 40.** The ledger redacts any run of 40 or more such characters as secret-shaped (ADR-008, `events.SECRET_PATTERNS`). The first build wrote the full hash and the note came back as `tree=<redacted:…>`. The existing gate notes already shorten (`sha=` is 16). The prefix is 32, not 16, because a builder controls the tree. With 64 bits, finding two trees with the same prefix takes about 2^32 hashes, which is feasible. With 128 bits it takes about 2^64. The comparison requires exactly 32 characters (`review.same_tree`). Test 1 checks the prefix against `git rev-parse HEAD^{tree}`.
- **The tree is handed from `run_make_check` to `write_gate` through module state in `review_io`** (`GATE_TREES`, keyed by the resolved root, taken once). The gate in `kgme review` is run by `kgme/cli.py`, which is not in the Outputs, so it cannot pass a tree. Cycle 1 read the tree when the note was written, after `make check`. Review cycle 1 F1 showed that was unsafe: a check that changes a tracked file, re-staged and committed, would be certified by a gate that never ran on it. Now the tree is read before the check, and kept only if the check left it the same. A follow-up that passes the tree from `cli.py` explicitly could remove the module state.

## Tests, red first
`tests/test_crew_trial_tree.py`: the handoff's five tests plus two from review cycle 1, with one module-level ADR-016 marker (`pytestmark = pytest.mark.blocking`). Their ledger is under `tmp_path`, because the test streams live in the main checkout, which this sandbox cannot write. The gate in the tests is the real `review_io.run_make_check` on a toy `Makefile` that appends a line to `checks.log` each time it runs, so the tests count the runs of `make check`.

| test | before the build | after |
|---|---|---|
| `test_a_gate_writes_the_tree_its_commit_carries` | red: the note had no `tree=` | green |
| `test_equal_trees_and_checks_skip_make_check_and_run_acceptance` | red: `run_merge_gate` took no `places` | green: no `make check`, acceptance ran, the line names gate 1 |
| `test_a_file_edited_after_the_gate_runs_make_check` | red: same | green |
| `test_a_gate_with_a_narrower_check_runs_make_check` | red: same | green |
| `test_a_red_trial_keeps_its_output_and_names_the_failing_test` | red: same | green: `trial-t.txt` written, the refusal names `tests/test_toy.py::test_x` and the file |
| `test_a_check_that_changes_a_tracked_file_records_no_tree` (cycle 1 F1) | red on the cycle 1 code by construction: that code hashed after the check, the re-staged commit matched, and the trial would skip | green: the note has no `tree=`, and `make check` ran twice (gate and trial) |
| `test_a_crew_records_the_skip_and_its_integration_gate_runs_make_check` (F2, F3) | red on the cycle 1 and cycle 2 code by construction: neither wrote a `task:<name>:trial` note | green: with the task name `record-gated-tree-and-skip-merge-trial`, the vendor linked and `KGME_CONDUCTOR=hermes`, the persisted trial note starts `vendor linked; trial ` and carries `green at gate 1, make check not repeated` whole; `make check` ran twice (the task's gate and the integration gate, none in the task's trial) |

The two later tests were written after their fixes, and they were not run against the earlier code: the sandbox refused putting the staged files back into the working tree. The "red" entries for them are reasoning, not runs.

Run in the sandbox after the build: `tests/test_crew_trial_tree.py`, `tests/test_crew_vendor.py` and `tests/test_review.py`, 23 passed. The suites that write the main checkout's test ledger (`test_crew_run`, `test_loop`, `test_review_run`, `test_loop_codex`, one policy cell) fail here with `PermissionError` only, 31 of 31. The review's gate, run outside the sandbox, is the measure. `ruff` is not on this builder's list, so the gate's lint is the measure for that too.

## Acceptance, pending
None of these is claimed here.
1. A crew task at `parallel = 1` integrates with "make check not repeated" on its gate line (the `task:<name>:trial` note): **pending, Michou and the conductor** (a live crew).
2. The crew's integration gate still runs `make check`: **pending, Michou and the conductor** (same crew). By construction the integration trial passes no gate tree, and the toy crew test counts it.
3. `make check` passes: **pending, Michou** (his terminal), and the review's gate.

## Michou's part: proposed wording for `docs/readers/review-loop.md`
The reader is his path. This builder did not edit it. Proposed replacement for the merge gate bullet:

> - **The merge gate.** Before a task branch merges: changed paths a subset of its Outputs; no human path, blocklisted path, symlink or binary; no secret (`[crew] scanner`, else the built-in rules); no zero-width or bidirectional control character; a dependency change refused (its toolbox row is a human path); the task's acceptance check green on the merge result in a trial clone, and `make check` green there unless the merge result's tree is the tree of the task's last gate, green and on the full check (the `gate:` note's `tree=`, the first 32 hex characters, read through a temporary index so the real one is untouched; a note with any `check=` never counts). Then the trial does not repeat `make check`, and its line reads `trial <sha>: tree <hash> green at gate N, make check not repeated`. A moved base, a file changed after the gate, or a narrower check runs the whole trial. A red trial keeps the last 4,000 characters of its output in `logs/scratch/crew/<run>/trial-<task>.txt` and names the failing tests in the refusal. What a skipped trial no longer checks per task, that the committed tree passes in a clean clone with a fresh environment, the integration gate still checks once on the whole. A refusal quarantines the task; green, `crew/<handoff>/integration` is moved to the trial's merge commit.

## Reversibility
Pass no `places` to `run_merge_gate` (or drop the `green_gate` lookup) and every task gets the full trial again. The `tree=` token is extra text on the gate note that `loop_state` ignores.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| A gate note without `check=` is the full check; any `check=` value never allows the skip | 2 | 0.1 | 0.2 | no; dispatched that way |
| The tree is recorded as a 32-character prefix because the ledger redacts 40 | 2 | 0.2 | 0.4 | no |
| Only the last gate note on the unit counts; a later red gate on the same tree blocks the skip | 2 | 0.2 | 0.4 | no |
| The gate's tree passes from `run_make_check` to `write_gate` through module state, because `cli.py` is outside the Outputs | 2 | 0.3 | 0.6 | no, listed |
| Review cycle 1 F4's docstrings were not added (ADR-034); the test helpers were renamed with effect prefixes | 1 | 0.1 | 0.1 | no |
| The clean-clone check moves from every task to the integration gate (from the handoff) | 3 | 0.4 | 1.2 | no, listed |
