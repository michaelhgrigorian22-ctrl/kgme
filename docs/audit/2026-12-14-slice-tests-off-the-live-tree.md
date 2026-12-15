---
id: AUDIT-0385
type: report
status: final
handoff: HANDOFF-0137
author: claude-code
source: inferred
sources: ["HANDOFF-0137", "HANDOFF-0056", "ADR-016", "ADR-023", "ADR-034", "kgme/atlas_read.py", "kgme/atlas_slice.py", "tests/test_atlas_slice.py"]
tier: 2
created: 2026-12-14T23:10:23-08:00
period: 2026-12-14
---

# HANDOFF-0137: the atlas slice tests no longer depend on how many documents name a file

Built on `crew/HANDOFF-0137/build`, cut from `main` at `d4820c0`. The only code file changed is `tests/test_atlas_slice.py`. `kgme/atlas_read.py` and `kgme/atlas_slice.py` were read and not edited.

## What changed
1. **No assertion that a named seed survives the default budget on the clone.** A new constant `WHOLE = 10_000_000` is a budget the test sets itself. It is large enough that the slice is not cut: the slice's last line is then `Complete: N nodes within B tokens.` (`atlas_slice.render_slice`), and the handoff test asserts that line. These assertions now pass `budget=WHOLE` (or `--budget WHOLE` through the CLI):
   - `test_a_handoff_slice_names_its_files_tests_and_importers`: the HANDOFF-0047 slice, the `kgme/session.py` block and its `tests:` and `imported by:` lists. The old `estimate(text) <= SLICE_BUDGET` line moved to item 2's test.
   - `test_c4_f10_from_a_subdirectory_the_base_is_the_containing_checkout`: `--slice HANDOFF-0047` and `--around ledger.py`, each looking for a named seed block.
   - `test_around_a_module_lists_its_importers_and_tests`: two `read_seed_list` entries for `kgme/ledger.py`.
   - `test_a_worktree_on_another_branch_gets_its_own_trees_slice`: `read_seed_list` on both trees.
   - `test_c1_f3_a_tests_dependencies_are_imports_not_importers`: a seed block, `read_seed_list`, and the `kgme/ledger.py (import)` heading.
   - `test_c2_f3_a_test_importing_a_test_is_kept_at_both_ends`: two `read_seed_list` calls.
2. **One test keeps the default budget on the clone.** `test_at_the_default_budget_a_slice_fits_and_its_last_line_names_what_was_cut` takes the HANDOFF-0047 slice at the default budget. It asserts only two things: the text fits `SLICE_BUDGET`, and the last line is either `Cut at the budget of 3000 tokens: …` or `Complete: N nodes within 3000 tokens.`. Both hold at any tree size.
3. **The search.** I read every test in the suite. Besides the six above, these were checked and kept as they are:
   - `test_a_tree_that_is_not_a_checkout_builds_and_drops_a_tier1_root`, `test_c1_f1_…`, `test_c5_f1_an_export_nested_in_a_checkout_is_its_own_tree`: each builds its own tree under `tmp_path`.
   - `test_c1_f2_…` and `test_c2_f2_…`: they assert the title and the absence of excluded paths, which hold at any budget.
   - `test_a_slice_names_nothing_under_memory_or_logs`: asserts only that something is named. The seeds come first, so this holds as long as anything fits.
   - `test_a_small_budget_truncates_and_names_what_was_cut`, `test_c1_f5_…`: they assert that the text fits and how it is cut, not what survives.
   - `test_c3_f9_…` and the `--around . --budget 1000` step of `test_c4_f10_…`: they set their own budget and name no seed. They assert only that the first kept block is a seed, and that every seed lies under `kgme/`.
   - `test_the_pure_half_…`, `test_c1_f4_…`, `test_c1_f7_…`: these use pure inputs and no tree.

## New case
`test_forty_documents_naming_the_first_seeds_leave_a_later_seed_whole` builds a tree under `tmp_path`, so it is not a checkout. The tree has `kgme/aa.py`, `kgme/ab.py`, `kgme/session.py` (importing `kgme/ledger.py`), `kgme/cli.py` and `tests/test_session.py` (both importing session), and a handoff whose Outputs are the three seeds. It also has forty readers under `docs/readers/`, each naming `kgme/aa.py` and `kgme/ab.py`, the two seeds that sort first. The test takes the slice at `WHOLE` and asserts four things: the last line starts `Complete: `, each of the first two seeds lists forty readers under `named by`, `tests/test_session.py` is in session's `tests` list, and `kgme/cli.py` is in its `imported by` list. These are the item 1 assertions, made on a tree as crowded as the one that broke `main`.

## Red first, then green
Each run was `uv run --frozen pytest -q tests/test_atlas_slice.py`.

Red, on `d4820c0` before any edit:
```
FAILED tests/test_atlas_slice.py::test_a_handoff_slice_names_its_files_tests_and_importers
FAILED tests/test_atlas_slice.py::test_c4_f10_from_a_subdirectory_the_base_is_the_containing_checkout
2 failed, 26 passed in 35.23s
```
The first test failed with `IndexError: list index out of range` at `text.split("## kgme/session.py (seed)\n", 1)[1]`. The second failed with `assert '## kgme/session.py (seed)' in …`, on output whose last line was `Cut at the budget of 3000 tokens: 238 nodes (seed 17, test 71, importer 45, import 36, document 69).`

The new case failed on its first build with `assert 41 == 40`: the handoff itself also names both seeds. It now counts only `docs/readers/` entries.

Green, after:
```
..............................                                           [100%]
30 passed in 38.75s
```
The two tests that were red, the item 2 test and the new case, selected with `-k "handoff_slice_names or c4_f10 or forty_documents or at_the_default_budget" -v`:
```
collected 30 items / 26 deselected / 4 selected
tests/test_atlas_slice.py ....                                           [100%]
======================= 4 passed, 26 deselected in 7.59s =======================
```

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| The item 2 test accepts `Complete: … within 3000 tokens.` as well as `Cut at …`, so that it holds at any size, including a tree small enough to fit whole | 1 | 0.1 | 0.1 | no |
| `test_c3_f9_…` and the `--around .` step of `test_c4_f10_…` are kept: their budget is set by the test and they name no seed | 1 | 0.2 | 0.2 | no |
| No new comments or docstrings (ADR-034); the existing ones are left as they are | 1 | 0 | 0 | no |

## Not checked here
`ruff` and `make check` were not run in the sandbox, because the session refused them. The review runs both.
