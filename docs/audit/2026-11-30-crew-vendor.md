---
id: AUDIT-0240
type: report
status: final
handoff: HANDOFF-0105
author: claude-code
source: inferred
sources: ["HANDOFF-0105", "kgme/workspace.py", "kgme/crew_io.py", "kgme/merge.py", "tests/test_workspace_vendor.py", "tests/test_crew_vendor.py"]
tier: 2
created: 2026-12-01T00:25:00-08:00
period: 2026-11-30
---

# HANDOFF-0105: crew workspaces and task trials see the vendored three.js

## What was built
1. **The workspace gets its own copy** (`kgme/workspace.py`).
   - `write_vendor_copy(main, where)` runs in `run_create` after `git worktree add` and before `uv sync`.
   - It uses the merge trial's rule, `read_vendor_link`, imported from `kgme.merge`. The import does not cycle: `kgme.merge` imports none of the crew modules, and `kgme.workspace` already reached it through `kgme.approve`. So `read_vendor_link` did not move, and `kgme/merge.py` is unchanged.
   - When the rule returns a folder, it is copied with `shutil.copytree` as a real directory into `<worktree>/logs/scratch/vendor`.
   - The record (`task.json`) gains `"vendor": true` or `false`.
2. **The task trial links the folder** (`kgme/crew_io.py`).
   - `run_task_trial` links main's folder into its clone by the same rule and the same code as `run_trial` (`kgme/merge.py`). The link is made after the merge and `core.hooksPath`, and before `make check`.
   - The result line starts with `vendor linked; ` when the trial linked the folder.
   - A conflict returns before the link, so its line carries no marker.

## A decision taken on the route
**Symlinks inside the vendor folder are left out of the copy** (`read_links`, the `ignore=` of `copytree`). The handoff does not cover this case. Neither default of `copytree` is safe here:
- **Kept as links**, a builder's write could go through them to main's files, which is the very thing the copy exists to prevent.
- **Followed**, a link could copy anything on the disk into the workspace.

Three.js 0.182.0 ships no symlinks, so leaving them out costs nothing today. Scores: stakes 1, edge 0.1, score 0.1. Not asked.

## Tests, red then green (this session)
New files: `tests/test_workspace_vendor.py` (four tests) and `tests/test_crew_vendor.py` (three). They build their fixtures with `repo`/`task` from `tests/test_workspace.py` and `fixture_main`/`GIT` from `tests/test_crew_run.py`. Neither of those files was edited.

**Red**, with the tests written and the engine's three hunks taken out:
```
tests/test_workspace_vendor.py::test_present_is_a_real_copy_and_recorded FAILED
tests/test_workspace_vendor.py::test_a_write_in_the_workspace_leaves_main_alone FAILED
tests/test_workspace_vendor.py::test_absent_gives_nothing_and_records_false FAILED
tests/test_workspace_vendor.py::test_a_symlinked_vendor_copies_nothing_and_touches_nothing FAILED
tests/test_crew_vendor.py::test_present_links_and_the_check_is_green FAILED
tests/test_crew_vendor.py::test_absent_is_red_and_unmarked PASSED
tests/test_crew_vendor.py::test_the_cleanup_leaves_mains_vendor_intact PASSED
E   AssertionError: a copy, never a link
E   FileNotFoundError: [Errno 2] No such file or directory: '.../work/handoff-9048-parse/logs/scratch/vendor/x'
E   KeyError: 'vendor'
E   KeyError: 'vendor'
E   assert False is True
========================= 5 failed, 2 passed in 6.58s ==========================
```
The two tests that passed are guards. Without any link, the check is already red and main's folder is already left alone. They are there so the fix cannot break either.

**Green**, after the change:
```
tests/test_workspace_vendor.py::test_present_is_a_real_copy_and_recorded PASSED [ 14%]
tests/test_workspace_vendor.py::test_a_write_in_the_workspace_leaves_main_alone PASSED [ 28%]
tests/test_workspace_vendor.py::test_absent_gives_nothing_and_records_false PASSED [ 42%]
tests/test_workspace_vendor.py::test_a_symlinked_vendor_copies_nothing_and_touches_nothing PASSED [ 57%]
tests/test_crew_vendor.py::test_present_links_and_the_check_is_green PASSED [ 71%]
tests/test_crew_vendor.py::test_absent_is_red_and_unmarked PASSED        [ 85%]
tests/test_crew_vendor.py::test_the_cleanup_leaves_mains_vendor_intact PASSED [100%]
============================== 7 passed in 7.05s ===============================
```
The hunks were put back and the green run repeated (`7 passed in 7.06s`). `tests/test_merge_vendor.py` (HANDOFF-0104) also stays green, with 11 passed.

## `make check` in this session: not green, for reasons outside the change
`make check` ran with the change in place.
- **Passed:** `ruff check`, `ruff format --check`, `kgme lint` and `kgme.mods`.
- **Pytest:** `98 failed, 1009 passed, 51 deselected, 76 errors`.

The builder's sandbox explains every failure read in the neighbouring suites (`tests/test_workspace.py`, `test_crew_run.py`, `test_merge.py`, `test_adapters.py`, `test_loop_codex.py`):
- `PermissionError: 'ps'`: the sandbox cannot list processes.
- `PermissionError` on `brain/logs/ledger-test/2026-11.jsonl`: the shared test ledger is outside this worktree's write allowlist.
- `uv` cannot spawn `kgme` in a fresh fixture venv: there is no network.
- The `tests/test_design_*` errors are this handoff's own bug. This worktree has no `logs/scratch/vendor`.

**Side by side, the full suite (`pytest tests -m "not agents"`), in this sandbox:**

| tree | failed | passed | errors |
|---|---|---|---|
| with the change (`make check`) | 98 | 1009 | 76 |
| without the engine hunks | 103 | 1004 | 76 |

The difference is exactly the five red tests above. The change turns no other test red, and it fixes none of the sandbox failures.

The merge trial's gate is the measure of record for the full suite. Michou's step 1 below repeats it on `main`.

## Review and numbering
- Review cycle 1 passed as AUDIT-0210, the review audit in the main checkout, on the staged diff sha 13ef92b6474039c1.
- This report was renumbered from AUDIT-0210 to AUDIT-0240 because AUDIT-0210 collided with that review audit. AUDIT-0240 is the id the conductor reserved clear of the review audits, which take the next numbers from the main checkout.

## Michou's part: pending, not claimed
- Remove the quarantined task: `kgme workspace remove handoff-0079-base-facts`.
- **Acceptance 1 (pending):** `make check` passes on `main`.
- **Acceptance 2 (pending):** the conductor reruns `kgme crew --handoff HANDOFF-0079`. Every task's record says `"vendor": true`, and no review gate is red on `tests/test_design_*`.

## How to check it
`uv run --frozen pytest -q tests/test_workspace_vendor.py tests/test_crew_vendor.py`

## How to remove it
Revert the commit. The copies are ignored scratch inside workspaces, and they go with `kgme workspace remove`. Nothing else reads the record's `vendor` key.
