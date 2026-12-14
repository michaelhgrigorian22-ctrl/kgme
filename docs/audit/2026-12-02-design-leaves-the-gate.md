---
id: AUDIT-0273
type: report
status: final
handoff: HANDOFF-0117
author: claude-code
source: inferred
sources: ["HANDOFF-0117", "ADR-033", "Makefile", "kgme/merge.py", "kgme/merge_rules.py", "tests/test_check_leaves_design.py"]
tier: 2
created: 2026-12-02T21:02:00-08:00
period: 2026-12-02
---

# HANDOFF-0117: the design suites leave `make check` and the design track closes

## What was built
1. **Items 1 and 2, the `Makefile`, are Michou's commit `5bbba0a`, not this builder's.** The write fence cannot hold a top-level file without an extension, so the `Makefile` was changed on `main` by hand before the crew started. The `check` target's pytest line gained `--ignore-glob="tests/test_design_*.py"`; the new `check-design` target runs `tests/test_design_precision.py`, `tests/test_design_sprites.py`, `tests/test_design_contrast.py` and `tests/test_design_station.py`, and nothing else. This builder did not edit the `Makefile`.
2. **`kgme merge design` refuses on a closed track** (item 3).
   - `kgme/merge_rules.py`: `read_closed(settings, track)` returns the value of `[tracks.<track>] closed`, or `""` when it is absent or empty.
   - `kgme/merge.py`: `run_merge` reads it first, before it touches the environment, the main checkout, the ledger or git. When it is set, it prints one line on stderr, `kgme merge: the design track is closed (ADR-033); nothing merges`, and returns 2. A dry run refuses the same way. When it is unset, nothing after that point changes.
   - The key is read from the parsed settings. `kgme.toml` does not have it yet: adding `closed = "ADR-033"` under `[tracks.design]` is Michou's part, and this builder did not edit `kgme.toml`.
3. **Nothing was deleted or moved** (item 5).

## The test file's name
The handoff names `tests/test_design_gate.py`. The file is `tests/test_check_leaves_design.py` instead, because the new `--ignore-glob="tests/test_design_*.py"` leaves out every file whose name starts with `test_design_`, and a test with the handoff's name would itself be left out of the gate it checks.

## Tests, red first
`tests/test_check_leaves_design.py`, five tests:

| test | before the build | after |
|---|---|---|
| `test_check_leaves_the_design_suites_out` | green (the `Makefile` was already on `main`, as expected) | green |
| `test_check_design_runs_the_four_suites_and_nothing_else` | green (same reason) | green |
| `test_read_closed` | red: `AttributeError`, no `read_closed` | green |
| `test_merge_refuses_a_closed_track` (blocking) | red: the merge went on to the main checkout | green: exit 2 twice (real and dry run), stdout empty, one line on stderr naming the closed track and `ADR-033`, and no call to the main checkout, `read_heads` or `run_trial` |
| `test_merge_path_unchanged_without_closed` | green | green: with no `closed` key the run reaches `read_heads` and returns 0, "nothing to do" |

The existing merge suites, run in the sandbox: `tests/test_merge_vendor.py` 11 passed; `tests/test_merge.py` 35 passed and 1 failed, `test_c3_f12_the_design_worktree_runs_the_main_checkouts_merge`, whose post-commit hook builds a new virtual environment in a fixture clone and could not (`Failed to spawn: kgme`; the sandbox denies the network). Its fixture `kgme.toml` has no `closed` key, so the refusal does not reach it. The review's gate, run outside the sandbox, is the measure.

## Measure (item 4)
What the builder's sandbox allows, and what it does not:
- **Not measured: `make check` before.** The before figure needs the four design suites, and this run does not start them. The handoff's own figure is about 12 minutes, with the station suite at 416.80 s.
- **Not measured: `make check` after, as the gate runs it.** `make` is outside this builder's allow list, and the sandbox denies binding a local port and the outbound network.
- **Measured: the gate's pytest line after**, `pytest -q tests -m "not agents" --ignore-glob="tests/test_design_*.py" --durations=30`, run once inside the sandbox: **5 min 47 s wall** (347.01 s in pytest), 891 passed, 87 failed, 40 errors, 51 deselected. The errors are the server tests (`PermissionError` on `bind`); the failures include tests that need the network or a fresh virtual environment. This figure is not the gate's time: failed tests end early, and one test ran until its 120 s deadline instead.
- The slowest 30 from that run (seconds, call phase):

| s | test |
|---|---|
| 120.69 | `tests/test_merge.py::test_c3_f12_the_design_worktree_runs_the_main_checkouts_merge` (ran to its deadline; red in the sandbox) |
| 21.38 | `tests/test_sync_guards.py::test_a_commit_arriving_during_a_push_is_pushed_by_its_own_hook` |
| 20.99 | `tests/test_sync.py::test_commit_with_the_hook_enabled_reaches_origin_by_itself` |
| 3.87 | `tests/test_atlas_slice.py::test_c1_f5_the_whole_text_fits_the_budget` |
| 3.24 | `tests/test_paths_worktree.py::test_the_hook_in_a_worktree_writes_the_main_checkouts_ledger` |
| 3.17 | `tests/test_coherence.py::test_the_whole_tree_is_coherent_in_a_fresh_clone` |
| 2.99 | `tests/test_atlas_slice.py::test_c4_f10_from_a_subdirectory_the_base_is_the_containing_checkout` |
| 2.77 | `tests/test_sync_guards.py::test_stalled_push_is_killed_with_its_helpers_and_is_one_transient_outcome` |
| 2.64 | `tests/test_sync_guards.py::test_a_wait_that_runs_out_is_one_transient_note_and_nothing_else` |
| 2.63 | `tests/test_atlas_slice.py::test_a_worktree_on_another_branch_gets_its_own_trees_slice` |
| 2.62 | `tests/test_merge.py::test_c7_f19_a_dry_run_and_a_new_design_head_leave_the_kept_trial_alone` |
| 2.29 | `tests/test_merge.py::test_c1_f4_a_second_trigger_waits_for_the_holder_instead_of_vanishing` |
| 2.14 | `tests/test_atlas_slice.py::test_a_handoff_slice_names_its_files_tests_and_importers` |
| 2.09 | `tests/test_merge.py::test_c5_f16_a_failure_while_landing_leaves_a_consistent_checkout_and_the_next_run_lands` |
| 2.09 | `tests/test_paths_worktree.py::test_the_guard_in_a_worktree_reads_the_outputs_list_the_launcher_wrote` |
| 2.05 | `tests/test_crew_integration_diff.py::test_a_trunk_commit_during_the_run_is_not_in_the_integration_diff` |
| 1.93 | `tests/test_atlas_slice.py::test_c2_f3_a_test_importing_a_test_is_kept_at_both_ends` |
| 1.93 | `tests/test_atlas_slice.py::test_a_slice_is_deterministic` |
| 1.93 | `tests/test_atlas_slice.py::test_c2_f2_equivalent_spellings_of_an_excluded_path_never_appear` |
| 1.91 | `tests/test_atlas_slice.py::test_a_slice_names_nothing_under_memory_or_logs` |
| 1.78 | `tests/test_crew_integration_diff.py::test_with_no_trunk_movement_the_integration_diff_is_the_two_dot_diff` |
| 1.76 | `tests/test_sync_guards.py::test_a_sync_arriving_during_a_push_waits_then_commits_and_pushes` |
| 1.74 | `tests/test_sync.py::test_c1_f3_the_atlas_is_regenerated_after_every_commit_on_any_branch` |
| 1.69 | `tests/test_merge.py::test_c1_f4_a_main_commit_during_the_trial_is_retried_and_lands` |
| 1.66 | `tests/test_merge.py::test_a_staged_file_makes_the_merge_wait_and_the_next_trigger_lands_it` |
| 1.65 | `tests/test_roles_run.py::test_run_writes_intent_and_outcome_events_carrying_the_role_id` |
| 1.55 | `tests/test_sync_guards.py::test_a_waiting_run_does_not_repeat_the_push_the_holder_just_attempted` |
| 1.52 | `tests/test_merge.py::test_c6_f16_a_ref_lock_inside_the_landing_is_blocking_named_and_latched` |
| 1.50 | `tests/test_merge.py::test_c4_f13_a_main_commit_after_the_quiet_check_never_lands_untested` |
| 1.50 | `tests/test_merge.py::test_c1_f3_the_merge_is_pushed_without_another_commit` |

The tests that are red in the sandbox (the server suite, the network tests) are missing from this table or shown too short, so the order is a lower bound. One `make check` before and one after from Michou's terminal give the real figures.

## Acceptance, pending
None of these is claimed here.
1. `make check` from Michou's terminal is green, and its time goes in this report: **pending, Michou**.
2. `make check` started from the conductor's session is green: **pending, the conductor**.
3. `make check-design` runs the four suites: **pending, Michou** (the target is his commit `5bbba0a`; `test_check_design_runs_the_four_suites_and_nothing_else` checks that it names them, not that they run).
4. `kgme merge design` refuses with the one line: **pending, Michou**, after he adds `closed = "ADR-033"` under `[tracks.design]` in `kgme.toml`. Until then the real command takes the old path; the refusal is tested with a fixture config.

## Michou's part, unchanged
`kgme.toml` `closed = "ADR-033"`; the line at the top of `docs/readers/cockpit-design.md`; archiving `CDH-0019` and `CDH-0034`.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| The test file is `tests/test_check_leaves_design.py`, not the handoff's name | 1 | 0.1 | 0.1 | no; dispatched that way |
| The refusal comes before the main checkout is resolved, so a closed track touches nothing, dry run included | 1 | 0.1 | 0.1 | no |
| An empty `closed` value counts as unset | 1 | 0.1 | 0.1 | no |

## Follow-up 2026-12-03

**Defect.** `tests/test_merge.py` built `SETTINGS` from the real `kgme.toml`. Three command-line tests fed the real file to `kgme merge design`. The post-commit hook test did it through `config_path()`, because its fixture had no `kgme.toml`. `test_c3_f12_a_branch_kgme_toml_never_governs_a_merge_into_main` and `test_c3_f12_the_design_worktree_runs_the_main_checkouts_merge` copied it into the fixture's main checkout, which the CLI reads as the governing file. With `closed = "ADR-033"` under `[tracks.design]`, 31 of 36 tests fail with "the design track is closed".

**Fix.** Tests only. `open_text` (pure) drops a `closed` line inside `[tracks.design]` and keeps the lanes. `closed_text` (pure) opens the text first and then adds `closed = "ADR-033"` once, so the key is never duplicated whether or not the input already carries it (review F1). `SETTINGS` is parsed from the open text. Each of the three fixtures now gets the open text through `write_open_config` (the hook test commits it on main before the hook is wired). Four new blocking tests (`test_f2026_12_03_*`) work from input that carries the closed key without editing `kgme.toml`:
- `open_text` drops the key and keeps the lanes.
- `closed_text` reads the key once from input that has it zero, one or two times.
- The module settings are open and keep the real lanes.
- The CLI refuses a fixture written from the closed text, naming ADR-033, then lands a design commit once the open text is written.

`kgme.toml` and `tests/test_check_leaves_design.py` are untouched.

**Summary lines** (`uv run --frozen pytest -q tests/test_merge.py`, in the builder's sandbox, with the real `kgme.toml` carrying no `closed` key, since the builder may not edit it):
- red, before the helpers existed: `3 failed, 36 passed in 155.63s (0:02:35)`. The red tests were the two new tests that need the helpers and the sandbox failure below. `test_f2026_12_03_the_module_settings_are_open_with_the_real_lanes` was already green because the real file has no key.
- red, F1's test before `closed_text` existed: `1 failed, 3 passed, 36 deselected` (`-k f2026`).
- green: `1 failed, 39 passed in 159.28s (0:02:39)`.

The "31 of 36" figure is the defect report's count with the key set. This report has no summary line of its own for that state, because the builder cannot write the key into `kgme.toml`. The new tests reproduce that state from text. The one failure left is `test_c3_f12_the_design_worktree_runs_the_main_checkouts_merge`, and the sandbox causes it. Its hook runs `uv run` in a fresh fixture project, which needs the network to build a venv ("Failed to spawn: `kgme`"). It fails the same way before and after the fix, and it runs at the review's `make check` outside the sandbox.

## Acceptance, 2026-12-13

1. **`make check` from Michou's terminal: green, at most 521 s wall.** Michou ran it on 2026-12-13 inside his landing script. The interval runs from the last of five merges, at 19:31:42, to the fast-forward of `main`, at 19:40:23. Because that interval contains the whole check, 521 s is an upper bound. The conductor read both times from the reflog of the main checkout; this builder did not measure them. It counts as green because the script moves `main` only when the check is green. The landing script is land-all.sh in folder keep/land-1211 of the conductor's profile, outside this repository: its line 117 runs the check, and its line 119 fast-forwards `main` only inside that if. The conductor read those lines; this builder did not. Nobody captured the pytest summary line, so this report has no pass or fail counts for that run.
   - Before: the handoff's figure, about 12 minutes. Nobody measured it again.
2. **A green gate on 2026-12-02 at 21:07:57, started from the conductor's session: met.** The note with key `gate:HANDOFF-0117:1` in `logs/ledger/2026-12.jsonl` (line 686) has time `2026-12-02T21:07:57.560-08:00` and summary `review:HANDOFF-0117 gate green failing=0`. The note's actor is `kgme.review`, and it falls inside one Bash call (intent 21:02:19, line 685; outcome 21:09:15) of Claude Code run `e822a7fb-d2f6-4d38-8d54-1e919d0f7a02`. These lines of the same file tie that run to the conductor:
   - Line 621, at `2026-12-02T20:45:59.442-08:00`, is the `kgme.agent` intent of run `01M8X3JDC20NHV2RC2DVK2CE0T` (key `agent:build.builder`). Its summary ends with `[conductor: hermes]`, the mark `kgme/conductor.py` puts on every run Hermes started.
   - Line 623, the first tool call of run `e822a7fb`, has as its parent `01M8X3JF8J2X4TXKY19627B1WG`, the id of line 621. The gate's Bash call (line 685) has line 623 as its parent.
   - Line 699, at `2026-12-02T21:09:29.516-08:00`, is the outcome of that agent run (`exit 0`), with the same mark.

   So the builder whose Bash call ran the gate of 21:07:57 was started from the conductor's session.
3. `make check-design` runs the four suites: **still pending, for Michou.** Nothing is claimed here.
4. `kgme merge design` refuses with the one line: **still pending, for Michou.** Nothing is claimed here.
