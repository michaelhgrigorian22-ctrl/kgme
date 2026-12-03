---
id: AUDIT-0271
type: report
status: final
handoff: HANDOFF-0115
author: claude-code
source: inferred
sources: ["HANDOFF-0115", "HANDOFF-0114", "HANDOFF-0117", "ADR-008", "ADR-016", "ADR-023", "ADR-034", "kgme/crew_resume.py", "kgme/crew_io.py", "kgme/workspace.py", "kgme/cli_parser.py", "kgme/review_run.py", "tests/test_crew_resume.py"]
tier: 2
created: 2026-12-02T22:10:00-08:00
period: 2026-12-02
---

# HANDOFF-0115: a crew that is started again continues where it stopped

Built on branch `crew/HANDOFF-0117/build`, on top of the commits of HANDOFF-0117 (AUDIT-0251) and HANDOFF-0114 (AUDIT-0254). Those commits are unchanged.

## What was built
The new code is in `kgme/crew_resume.py`. The other modules only call into it. The exception is `run_crew`, which is now a thin wrapper around `run_crew_steps` so that a stop can be caught around the whole run.

1. **The plan is reused** (item 1). The plan's PASS note now reads `crew <handoff> plan <n> PASS sha=<plan sha> blob=<blob> plan=crew/<run>/plan.md` (`crew_resume.plan_pass_summary`). Here `blob` is the git blob hash of the handoff file. On a later start, `run_reused_plan` looks for the latest PASS note whose `blob` matches the handoff file as it is now. If it finds one, it reads the plan file and checks the plan's own hash. It then writes a `plan:reused` note, prints `kgme crew <handoff>: plan reused from run <id>` and skips the planner and the plan review. A changed handoff file, a missing or edited plan file, or `--fresh` plans again.
   - Deviation: the note holds the **first 16 hex characters** of the blob hash, not all 40. The ledger redacts any run of 40 such characters as secret-shaped (ADR-008). The first build wrote all 40, and the note came back as `blob=<redacted:…>`, so nothing was ever reused. This is the same cause AUDIT-0270 met for `tree=`. 16 is enough here because the blob only says "same handoff file". The plan's own `sha=` is checked against the file as well.
2. **Integrated tasks count as done** (item 2). `read_done` counts a task as done when it has a `task:<name>:integrated` note from a run that used the same plan, and the commit that note names is an ancestor of `crew/<handoff>/integration` (`git merge-base --is-ancestor`). A run used the plan if its PASS note or its `plan:reused` note carries the plan's `sha=`. Done tasks are not built again. They count for the majority-vendor choice and are checked again at integration.
3. **A passed task goes straight to the merge gate** (item 3). For a task that is not done, `read_start` reads the workspace record. If the record is `open` or `released`, its worktree is there and its Outputs are the task's, then `read_task_passed` diffs the record's base against its branch head. It looks for an `ok` outcome with ` PASS ` and that diff's `sha=` on the task's unit. This is the same hash `kgme review` takes of the staged diff, and the tests take the stub's PASS hash from `git diff --staged` the same way. On a match the task goes to the merge gate with no builder. On no match the builder runs again **in the existing workspace**, which is how a task stopped mid-build continues. A released workspace keeps its `quarantine/<run>/<task>` branch, and the merge gate reads that branch from the record.
4. **Ctrl-C is a stop** (item 4). `run_crew` runs the steps under `crew_resume.run_stoppable`. On `KeyboardInterrupt` it ignores further SIGINTs while it does the following:
   - ends the builder's process group recorded in the workspace record (`workspace.kill_recorded_group`);
   - closes any open review or loop intent the run left on the plan, task or integration unit, with an `error`/`transient` outcome `ended by the stop of crew run <id>`;
   - writes **one** crew outcome, `crew <handoff> run <id> interrupted in task <name> at <plan|build|merge gate|integration>; workspace <name> left open` (`error`, `transient`, referring to the crew's intent);
   - prints one line on stderr and returns 130, with no traceback.

   The workspace is not touched.
5. **A leftover is named** (item 5). Before dispatch, `read_leftover` names the first leftover that blocks a task's start, and the crew exits 2 with one stderr line and a `refused`/`blocking` outcome for its intent. The leftovers it names:
   - a worktree folder with no record;
   - a record that cannot be resumed (quarantined under `--fresh`, Outputs changed, worktree gone, or any open workspace under `--fresh`). For these the command is `kgme workspace remove <name>`;
   - a branch `crew/<handoff>/<task>` with no workspace. For this the command is `git branch -m <branch> <branch>-<first 8 of its head>`, which keeps its commits.

   `kgme workspace remove` now prints `<name>: removed; branch <branch> stays, \`git branch -D <branch>\` deletes it`.
6. **The start says what it will do** (item 6). Before any builder runs, the crew prints `kgme crew <handoff>: done: …; to build: …[; to the merge gate: …]; waiting on a quarantined one: …`. A quarantined workspace counts as waiting, and so does every task after it. With a reused plan this line comes before any agent runs. With a new plan it comes after the planner and the plan review, which have to run first to know the tasks.
7. **The misleading line** (item 7): **the cause is fixed.** See the next section.
8. **Its own module** (item 8). `kgme/crew_resume.py`, about 530 lines after review cycle 3. `crew_io.py` grew by 63 lines, to 1,130; most of the growth is the `run_crew` wrapper and its explicit argument list.

Two more things came out of the same restart path, both in `crew_resume`:
- **The integration review is not repeated for a diff it already passed.** A second start of a finished crew has the same integration diff. Reviewing it again would refuse cycle 2 for lack of dispositions, or, given dispositions, halt on "diff reviewed before". `read_standing_pass` accepts the earlier PASS only when it **still stands**: the unit's last review verdict is a PASS for this exact diff hash, and the unit is neither halted (no `halt:` note since the last override) nor at a measured halt. The crew prints `integration review PASS reused for the same diff`.
- **A new integration diff in a later run gets a stated disposition line**, so its cycle N is not refused (`read_new_run_dispositions`, read inside `run_integration_review`, whose signature is unchanged).

## Review cycle 1 (AUDIT-0255): what changed
- **F1, a stop closes the builder's tool intents.** `read_left_open` now walks the run's tree. It starts from the crew intent and the first intent of each of the run's units (the parent the loop, the Codex adapter and the hooks give their events). Every open intent that hangs from that tree after the crew intent gets a closing outcome, whatever its job (`tool:shell`, `tool:apply_patch`, the loop's, the review's). The builder's group is ended through `workspace.kill_recorded_group`. When that cannot run (`ps` refused, as in this sandbox), `run_group_ended` falls back to `os.killpg(pgid, SIGTERM)`. Test: `test_a_stop_ends_the_builders_group_and_closes_its_tool_intents`. It uses a real `sleep` in its own session, recorded through `crew_io.write_process`, plus an open loop intent and an open `tool:shell` intent. It asserts the process ended and that no intent in the ledger is left open.
- **F2, `--fresh` with the same plan again.** In `run_plan_loop`, `run_standing_plan` takes the place of the review when the planner returns a plan whose review PASS still stands (as above) **and** whose PASS note names the same plan `sha=` and the same handoff `blob=`. Any other repeat goes to `run_cycle` as before, and a genuine "diff reviewed before" still halts. Test: `test_fresh_with_the_same_plan_again_dispatches`.
- **F3, a released task after another task moved the head.** `run_merge_gate` now judges the task's own changes from `read_fork_point`, the merge base of the integration head and the task branch. Before, it diffed straight from the head, so files that later tasks had integrated looked like deletions outside the Outputs. The trial still merges onto the current integration head. For a task built from the current head the merge base is the head, so nothing changes there. Test: `test_a_released_task_integrates_after_another_task_moved_the_head` (a refused and released, b integrated in between).
- **F4, a reused PASS must still stand.** Plan reuse, the task's PASS lookup and the integration reuse all go through `read_standing_pass`: last verdict, same hash, no halt. A later BLOCK or a halt sends the unit back through `run_cycle`, which refuses a halted unit until an override. Tests: `test_a_halted_integration_is_not_passed_by_an_earlier_pass` and `test_a_halted_plan_is_not_reused`.
- **F5, waiting is transitive in any order.** `settle_waiting` repeats until nothing changes, and it takes waiting tasks out of the build, resume and merge gate lists. Test: `test_waiting_reaches_every_dependent_in_any_order` (plan order c, b, a; a quarantined; b with a passed workspace).
- **F6, docstrings: rejected** under ADR-034. None were added.
- **F7, advisory.** The disk-reading helper is renamed `read_plan_pass_summary`. The module stays one file, split by function along its own seams. Splitting it further is a follow-up, not this diff.

## Review cycle 2 (AUDIT-0256): what changed
- **F1, the stop walks through closed events too.** Claude Code's hooks hang each later call from the session's first event. When that first call has closed, `read_left_open` still has to reach the calls below it. It now walks every event after the crew intent (any kind, open or closed) from the roots, and closes only the intents that no outcome answers. Test: `test_a_stop_closes_a_hook_call_under_a_closed_first_call`, run red first (`['call-2']` was left open).
- **F8, the integration reviewer follows the builders that really ran.** A done task's vendor is read from its last `task:<name>:start` note (`read_built_by`), which records the harness it was built with after any Codex-to-Claude fallback. A task held in a workspace takes its harness and model from the workspace record (`with_record`). The Codex readiness fallback applies only when a builder will run, never to a task that goes straight to the merge gate. Test: `test_a_restart_reviews_integration_by_the_other_vendor_of_the_real_builders`. Two planned Codex tasks fall back to Claude, the run stops in the third, and the restart's integration reviewer is the Codex reviewer. Run red first: the reviewer was `claude-opus-5-5`.
- **F6, docstrings: rejected again** under ADR-034, on Michou's standing instruction in this dispatch. The reviewer notes that ADR-034 reads `proposed` in the main checkout. That standing is Michou's to settle, and a finding blocking two cycles goes to the arbiters by itself.
- F2 to F5 are marked resolved by the reviewer.

## Review cycle 3 (AUDIT-0257): what changed
- **F8, a fallback in a resumed workspace is recorded.** When a held workspace's task falls back from Codex to Claude before its builder runs again, `write_held_task` writes the resolved harness and model into the workspace record first. The session launch then reads the record's model, and a later restart that sends the task straight to the merge gate restores the vendor that really built it. Test: `test_a_fallback_in_a_resumed_codex_workspace_is_recorded`, run red first (the record kept `codex`/`gpt-toy`). It covers three starts. The first is interrupted in Codex work. The second falls back to Claude in the existing workspace, gives the builder `claude`/`claude-toy` and is interrupted at the merge gate. The third is a cached restart, whose start note reads `claude/claude-toy` and whose integration reviewer is the Codex one.
- F1 to F5 are marked resolved. F6 is kept as an exception for the approval record. F7 stays a follow-up.

## Item 7: where `cycle N needs --dispositions` came from
The line is printed by `kgme/review_run.py` `run_cycle`, which refuses any cycle after the first that has empty dispositions. The plan's review unit, `<handoff>:plan`, keeps its cycles across crew runs, because the ledger is read over all of them. Each new start called `run_plan_loop` with no findings, so the planner's first reply had no `## Dispositions` section. `run_cycle` was then asked for cycle N > 1 with empty dispositions. It printed the line and returned 2. The loop read 2 as "not PASS", fed the last audit's table back to the planner, and asked again. That is why the line came "just before the plan review passes or blocks". It cost one planner run per start. When the planner returned the same plan, it also cost a "plan seen before" or "diff reviewed before" stop, which is what the red run of `test_a_released_workspace_after_a_red_trial_goes_to_the_merge_gate` showed before the build: `cycle 2 needs --dispositions` followed by `plan stopped`.

The fix is in `crew_resume.read_carried`, called once at the top of `run_plan_loop`:
- When the unit has cycles and the last one left blocking findings, the planner's **first** request of the run carries that audit's findings table, the settled rulings and the last plan, so its reply answers them.
- For the run's first review only, when the planner gives no dispositions, the cycle gets a stated line: `(crew run <id> plans again from the handoff, review cycle N; …)`. The line says whether the earlier findings were given to the planner or the last review blocked nothing.

Later cycles of the same run are unchanged. A planner that ignores findings there still meets the true refusal. `test_fresh_plans_again_and_builds_every_task` asserts the line no longer appears and that the planner runs once.

## Tests, red first
`tests/test_crew_resume.py` has seventeen tests. Eight were written red first with the build: the handoff's seven, plus one for `workspace remove`. Six came from review cycle 1, two from cycle 2 and one from cycle 3, each run red against the code before its fix (see the review sections above). All of them run on a toy repository with a stub builder, the toy reviewer and the real merge gate (a stub wraps it to count and to refuse), with no agent and no browser. They carry one module-level ADR-016 marker (`pytestmark = pytest.mark.blocking`). Their ledger is under `tmp_path`, because the test streams are in the main checkout, which this sandbox cannot write. The stub builder writes a PASS outcome with the hash of `git diff --staged` before it commits, as `kgme review` would. SIGINT is a real `os.kill(os.getpid(), SIGINT)` from inside the stub builder or gate.

| test | before the build | after |
|---|---|---|
| `test_a_second_start_on_an_unchanged_handoff_reuses_the_plan` | red: the planner ran on cycles 1 and 2 (`[1, 2]`) | green: zero planner calls, `plan reused from run <first>`, nothing built, exit 0 |
| `test_a_start_stopped_in_task_b_builds_only_b_the_next_time` | red: the SIGINT went through as `KeyboardInterrupt` | green: the second start builds `b` only and prints `done: a` and `to build: b` |
| `test_a_workspace_with_a_commit_and_a_pass_goes_to_the_merge_gate` | red: same | green: no builder, the merge gate for `b`, integrated |
| `test_a_released_workspace_after_a_red_trial_goes_to_the_merge_gate` | red: `cycle 2 needs --dispositions`, then `plan stopped` | green: no builder, the merge gate for `b`, integrated |
| `test_sigint_during_a_task_is_one_interrupted_outcome_and_exit_130` | red: `KeyboardInterrupt` | green: 130, one stderr line, no traceback, one `interrupted` outcome naming `task a` and `build`, no open crew intent, the workspace still `open` |
| `test_a_leftover_branch_with_no_workspace_is_named_and_exits_2` | red: `CalledProcessError` from `git worktree add -b` | green: exit 2, one line naming the branch and `git branch -m`, no builder, the intent closed |
| `test_fresh_plans_again_and_builds_every_task` | red: `run_crew` had no `fresh` | green: one planner call, both tasks built, no `needs --dispositions` |
| `test_workspace_remove_says_the_branch_stays` | red: printed `<name>: removed` | green: names the branch and `stays` |

Runs in the sandbox after cycle 3's fix: `tests/test_crew_resume.py`, `tests/test_crew_integration_diff.py` and `tests/test_crew_trial_tree.py`, 26 passed. Runs after the build: `tests/test_crew_trial_tree.py` 7 passed, and `tests/test_workspace.py` 4 of 5 passed. The fifth is `test_quarantine_kills_renames_moves_and_locks`: this sandbox refuses `ps` (`PermissionError`), and the test does not reach my diff. `tests/test_crew_run.py` fails here at its first ledger write (`PermissionError` on the main checkout's `logs/ledger-test`), 7 of 7. `ruff` is not on this builder's allow list. The review's gate, run outside the sandbox, is the measure for these.

## Acceptance, pending
None of these is claimed here.
1. On a real adopted handoff: start the crew, press Ctrl-C during the second task, and start it again. The second start reuses the plan, skips the first task and prints both facts. **Pending, Michou and the conductor.**
2. The ledger shows one `interrupted` outcome and no intent without an outcome. **Pending, Michou and the conductor** (same run). The toy test checks the crew intent. In the real run the loop's and the review's open intents under the stopped task are closed by `write_children_closed`, and that is not yet seen live.
3. `make check` passes. **Pending, Michou** (his terminal), and the review's gate.

## Decisions for the approval screen (from the handoff, ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| A reused plan is trusted on the handoff file's hash alone, not reviewed again | 3 | 0.4 | 1.2 | no, listed |
| A released task returns to the merge gate without a new review | 3 | 0.4 | 1.2 | no, listed |
| Resume is the default and `--fresh` the exception | 2 | 0.4 | 0.8 | no, listed |
| `workspace remove` keeps leaving the branch; the crew reports it | 2 | 0.3 | 0.6 | no, listed |

The builder's own decisions:

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| The blob hash is kept as a 16-character prefix, because the ledger redacts 40 | 2 | 0.1 | 0.2 | no |
| A stopped task without a PASS is built again in its open workspace, not a new one | 2 | 0.3 | 0.6 | no, listed |
| `--fresh` treats an open or quarantined workspace as a leftover (exit 2), so "builds every task" never builds on top of an old workspace | 2 | 0.3 | 0.6 | no, listed |
| The leftover branch's command renames it (`git branch -m … -<sha8>`), keeping its commits, rather than `git branch -D` | 2 | 0.3 | 0.6 | no, listed |
| An integration diff that already passed review is not reviewed again on a later start, while that PASS still stands | 2 | 0.3 | 0.6 | no, listed |
| Under `--fresh`, a plan identical to the one whose PASS still stands, for the same handoff file, is not reviewed again (review cycle 1 F2) | 2 | 0.3 | 0.6 | no, listed |
| The merge gate judges a task's changes from the merge base, not the moved head (review cycle 1 F3) | 2 | 0.2 | 0.4 | no |
| Review cycle 1 F6's docstrings were not added (ADR-034) | 1 | 0.1 | 0.1 | no |
| Item 7 is fixed at its cause (findings carried into the first request, plus one stated disposition line for the run's first review), not just reworded | 2 | 0.2 | 0.4 | no |

## Michou's part: proposed wording for `docs/readers/review-loop.md`
The reader is his path. This builder did not edit it. Proposed new bullet for "The crew", after "Integration and approval":

> - **Stopping and starting again (HANDOFF-0115).** Ctrl-C stops a crew: it ends the builder's process group, closes what the run left open, writes one `interrupted` outcome naming the task and the step (`plan`, `build`, `merge gate`, `integration`), leaves the workspace open and exits 130 with one line. `kgme crew --handoff HANDOFF-NNNN` started again continues. The plan is reused when the handoff file is unchanged (its PASS note carries the file's blob hash and the plan's path; `plan reused from run <id>`). A task integrated for that plan, whose commit is on `crew/<handoff>/integration`, is done. An open or released workspace whose branch holds a commit with a PASS for that diff goes straight to the merge gate. Any other open workspace is built again where it stands. A quarantined one waits, with everything after it. Before any builder runs, the crew prints what is done, what it will build, what goes to the merge gate and what waits. A branch, a worktree or a record that blocks a start is named in one line with the command that clears it (exit 2), never a traceback. `kgme workspace remove` leaves the branch and says so. `--fresh` plans again and builds every task. It treats every earlier workspace as a leftover, and earlier integrations do not count.

And in the commands table, the crew row: `kgme crew --handoff HANDOFF-NNNN [--fresh]`.

## Reversibility
`--fresh` gives the old behaviour on any run, except that a leftover is named instead of crashing. Reverting the commit removes the rest. The new tokens on the PASS note (`blob=`, `plan=`) are extra text that nothing else reads.
