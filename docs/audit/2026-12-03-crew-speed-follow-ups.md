---
id: AUDIT-0333
type: report
status: final
handoff: HANDOFF-0118
author: claude-code
source: inferred
sources: ["HANDOFF-0118", "HANDOFF-0110", "AUDIT-0254", "AUDIT-0258", "AUDIT-0262", "AUDIT-0293", "ADR-015", "ADR-016", "ADR-023", "ADR-034", "kgme/review_io.py", "kgme/review_run.py", "kgme/cli.py", "kgme/crew_io.py", "kgme/crew_resume.py", "kgme/crew_resume_io.py", "kgme/crew_cost.py", "kgme/loop_outputs.py", "tests/conftest.py"]
tier: 2
created: 2026-12-03T06:10:00-08:00
period: 2026-12-03
---

# HANDOFF-0118: the follow-ups the crew-speed reviews left open

Built on branch `crew/HANDOFF-0110/build`, on top of the eight commits of HANDOFF-0110 (through `dc2991c`, PASS in AUDIT-0293). Those commits are unchanged. No comment or docstring was added (ADR-034). Code that was moved kept what it had.

## What was built

1. **The gate's tree is passed, not stored** (AUDIT-0254 F5). `review_io.run_make_check` now returns `(code, output, tree)`. `GATE_TREES` and `take_gate_tree` are deleted. `review_run.write_gate` takes `tree: str = ""` and no longer reads module state. `kgme/cli.py` and the crew's Codex route (`crew_io.run_codex_cycle`) pass the tree they got from the gate. The integration route already passed its own tree and is unchanged.
2. **`kgme/crew_resume.py` is split** (AUDIT-0258 F7). It drops from 530 to 155 lines and keeps only pure code: the constants, `Progress`, `Carried` and `Start`, and the decisions `blob_hash`, `is_verdict`, `plan_runs`, `done_builders`, `with_record`, `settle_waiting`, `passed_result` and `left_open`. `plan_runs` and `left_open` were `read_plan_runs` and `read_left_open`. They lost the effect prefix because they are pure (review cycle 1 F5). The rendering also stays: `start_line`, `done_rows` and `removed_line`. Everything that reads the ledger, git or the disk, writes the ledger or a workspace record, or ends a process moved verbatim to the new `kgme/crew_resume_io.py` (396 lines). `kgme/crew_io.py` calls the effects through `crew_resume_io`. All 17 tests in `tests/test_crew_resume.py` pass without a single edit.
3. **`read_power` moved to `kgme/crew_io.py`** (AUDIT-0262 F9). `crew_cost.py` keeps `Power`, `parse_power` and the arithmetic, and no longer imports `subprocess`.
4. **`Makefile` can be an Output.** `loop_outputs.parse_outputs` keeps the top-level names listed in `BARE_NAMES = ("Makefile",)`. Any other top-level name without an extension is still dropped. `kgme workspace create` checks a task's Outputs with `parse_outputs` (`kgme/workspace.py:141`), so it now accepts `Makefile`.

## Tests, red first

Each new test carries `@pytest.mark.blocking`.

- `tests/test_crew_trial_tree.py::test_two_gates_in_one_process_each_write_their_own_tree` (item 1). Two worktrees are gated one after the other in the same process. Each `gate:` note carries its own tree, and that tree equals the `git write-tree` of its staged index.
- `tests/test_crew_trial_tree.py::test_review_io_holds_no_module_level_mutable_mapping` (item 1).
- `tests/test_crew_cost.py::test_crew_cost_imports_no_subprocess` (item 3). It parses the module's imports with `ast`.
- `tests/test_loop_outputs.py::test_outputs_keep_the_makefile_and_drop_other_bare_top_level_names` (item 4).

Before the change: `1 failed` (loop_outputs), `1 failed, 18 deselected` (crew_cost), `2 failed, 7 deselected` (trial tree). After: `4 passed in 0.52s`, and `17 passed` for `tests/test_crew_resume.py`.

Added in review cycle 1 (F3): `tests/test_loop_outputs.py::test_workspace_create_takes_the_makefile_among_a_tasks_outputs`. The test calls `workspace.run_create` against a folder that already exists. With `Makefile` among the Outputs, the Outputs check passes, and the call stops at the "exists" refusal before it creates a worktree. With `LICENSE` it is still refused as an Output.

## Deviations and files outside Outputs

- **`tests/conftest.py` changed by one line** (outside the handoff's Outputs, inside the level's `tests/`). Its autouse fixture patched `crew_cost.read_power`. With the function moved, that `setattr` fails for every test in the suite, so the fixture now patches `crew_io.read_power`. The same switch is made in two places in `tests/test_crew_cost.py`. A task merge gate that counts only the listed Outputs would refuse this path.
- **Rendering stays in `crew_resume.py`.** `kgme/workspace.py` imports `crew_resume.removed_line`, and `workspace.py` is not an Output. The rendering functions are pure, so they sit beside the pure decisions. They were not moved to a module this handoff does not own. Decision score: stakes 1, edge 0.3, product 0.3. Not asked.
- **Acceptance 3 cannot be met within these Outputs.** `kgme/review_run.py` (598 lines) and `kgme/cli.py` (474 lines) were already over 400 lines when the handoff was written. HANDOFF-0110 added 4 and 5 lines to them, and this handoff takes one line off `review_run.py`. No item of the What shrinks either file. Splitting them needs a new module that is not in Outputs (for example, the arbiter functions out of `review_run.py`, or the `review` command out of `cli.py`). This belongs in a follow-up handoff. Decision score: stakes 2, edge 0.4, product 0.8. Listed for the approval screen.
- `kgme/crew_io.py` grows by 12 lines to 1,148. The handoff leaves its size to a handoff of its own.
- **Commits are one per path, not one per item.** The session's rule is `git commit --only PATH`, one path per call, so a commit cannot split `kgme/crew_io.py`'s hunks by item. An item reverts as the group of files it touched. Items 1 and 2 touch disjoint lines, items 3 and 4 touch disjoint files.

## Review findings rejected or left for later

- Cycle 1 and 2 F1 (acceptance 3, `cli.py` and `review_run.py`). Rejected by the builder: either fix needs a module outside Outputs or a changed acceptance item. Sent to the arbiter pair after two cycles, which settled it as **advisory** (split: `claude-opus-5-5` and `claude-fable-5-1` both said advisory, and the loop took claude-opus-5-5's option, reversible, blast radius 1). **For the approval screen: acceptance 3 is unmet for `kgme/cli.py` (474 lines) and `kgme/review_run.py` (598 lines).** Their split goes to a follow-up handoff that lists the new modules among its Outputs. Every module the What reshapes is under 400 lines.
- Cycle 2 F8 (`tests/conftest.py` outside Outputs): acknowledged. It needs Michou's acknowledgement on approval, or the path listed in a superseding handoff.
- Cycle 1 F6 (the deleted docstring of `run_make_check`). Rejected: the session's ADR-034 instruction is no docstring in code that is changed, and the function's body was changed.
- Cycle 1 F2 and F4 (rendering placement, `crew_resume_io.py` at 396 lines): advisory. Both are left for the follow-up that may touch `kgme/workspace.py` and split the interrupt path.

## How to check it

`uv run --frozen pytest -q tests/test_crew_trial_tree.py tests/test_crew_cost.py tests/test_loop_outputs.py tests/test_crew_resume.py`, and `make check` at the gate.
