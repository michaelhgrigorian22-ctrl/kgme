---
id: HANDOFF-0115
type: handoff
created: 2026-12-02T19:50:00-08:00
from: michou
to: claude-code
tier: 2
status: open
depends_on: []
---

# Proposal 0115: a crew that is started again continues where it stopped

Drafted by the conductor on Michou's word of 2026-12-02. Third of five: 0113, 0114, 0115, 0112, 0116.

## Why
- **Every start begins from nothing.** `run_crew` plans, has the plan reviewed, then walks the tasks with an empty `done` set (`kgme/crew_io.py:733` and `:765`). On 2026-12-02 the HANDOFF-0079 crew was started five times before 19:35.
- **What that cost in one day:**
  - Seven plan reviews on the OpenAI key (`HANDOFF-0079:plan` cycles 4 to 10), for a plan that had passed on 2026-11-30.
  - Task `base-facts` built four times and passed review twice (commits `50308db` and `be6dd92`), with nothing integrated.
  - Two new plan findings (F5, F6) that were real, and each restart planned afresh to meet them.
- **Stopping is not a supported act.** Ctrl-C at 14:37 printed a Python traceback, left the crew's intent without an outcome and left the workspace open.
- **The next start then crashed.** `kgme workspace remove` leaves the branch by design ("the branch stays, his to delete", `kgme/workspace.py:327`). `run_create` makes the branch anew with `git worktree add -b` (`kgme/workspace.py:154`), git refused, and the crew died in a traceback after its plan had passed. The fix that day was a `git branch -m` by hand.
- **A passed task lost to a flaky trial cannot be tried again.** The 14:58 run quarantined `base-facts` on a red trial with a PASS and a commit behind it. `kgme workspace release` exists, and nothing sends a released task back to the merge gate.

## What
1. **The plan is reused.** The plan's PASS note records the handoff file's blob hash and the plan's path. A later start with the same handoff file reuses that plan and prints `plan reused from run <id>`. A changed handoff file, a missing plan file or `--fresh` plans again.
2. **Integrated tasks count as done.** A task with a `task:<name>:integrated` note for that plan whose commit is an ancestor of the integration head is not built again.
3. **A passed task goes straight to the merge gate.** An open workspace whose branch holds the task's commit, with a PASS on its unit for that commit's diff, is not rebuilt. The same holds for a workspace Michou released after a merge-gate refusal.
4. **Ctrl-C is a stop.** The crew ends its builder's process group, writes one `interrupted` outcome naming the task and the step, leaves the workspace open, and exits 130 with one line and no traceback.
5. **A leftover is named, not crashed on.** A branch, a worktree or a record that blocks a task's start produces one line with what it is and the command that clears it. `kgme workspace remove` prints that the branch stays, and its name.
6. **The start says what it will do.** Before any agent runs: tasks done, tasks to build, tasks waiting on a quarantined one.
7. **The misleading line goes.** Each start prints `kgme review: cycle N needs --dispositions` just before the plan review passes or blocks. The conductor has not traced where it comes from. The builder finds the cause and either fixes it or makes the line say what is true.
8. **The new code lives in its own module.** `kgme/crew_io.py` is 1,007 lines and already carries a reviewer's advisory for it.

## Tests, red first
Each on a toy repository with stub builder, reviewer and gate, no agent and no browser:
- Two starts on one unchanged handoff: the second calls the planner zero times.
- A first start that integrates task A and is stopped in task B: the second builds B only.
- A workspace with a commit and a PASS: the next start runs the merge gate and no builder.
- A released workspace after a red trial: the next start runs the merge gate.
- SIGINT during a task: one `interrupted` outcome, exit 130, no traceback on stderr.
- A leftover branch with no workspace: exit 2 and the one-line message.
- `--fresh` plans again and builds every task.

## Outputs
- `kgme/crew_resume.py` (new)
- `kgme/crew_io.py`, `kgme/crew.py`, `kgme/workspace.py`, `kgme/cli_parser.py`, `kgme/cli.py`
- `tests/test_crew_resume.py` (new)
- one report under `docs/audit/`

## Michou's part (diffs pending, his paths)
- `docs/readers/review-loop.md`: the crew section gains stopping, starting again and `--fresh`.

## Acceptance test
1. On a real adopted handoff: start the crew, press Ctrl-C during the second task, start it again. The second start reuses the plan, skips the first task and prints both facts.
2. The ledger shows one `interrupted` outcome and no intent without an outcome.
3. `make check` passes.

## Reversibility
`--fresh` gives today's behaviour on any run. Reverting the commit removes the rest.

## Decisions (ADR-023)

| decision | stakes | edge | score | asked |
|---|---|---|---|---|
| A reused plan is trusted on the handoff file's hash alone, not reviewed again | 3 | 0.4 | 1.2 | no, listed |
| A released task returns to the merge gate without a new review | 3 | 0.4 | 1.2 | no, listed |
| Resume is the default and `--fresh` the exception | 2 | 0.4 | 0.8 | no, listed |
| `workspace remove` keeps leaving the branch; the crew reports it | 2 | 0.3 | 0.6 | no, listed |

## Needs from Michou
Nothing beyond adoption. The four listed decisions are for the approval screen.
